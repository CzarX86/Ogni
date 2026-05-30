"""
ASAAS REST client for payment gateway integration.

Design:
- Uses httpx for async HTTP (already installed in project)
- Tenacity for retry with exponential backoff on transient failures
- Sandbox/production toggle via ASAAS_SANDBOX env var
- No card data storage (PCI-DSS scope avoidance)
- Stateless: creates httpx.AsyncClient per call (acceptable for infrequent ops)

Retry policy:
- HTTP 4xx: not retryable (client errors, bad request data)
- HTTP 5xx, timeout, network errors: retry up to 3 times (exponential backoff 2-10s)
- Missing ASAAS_API_KEY: fail fast at constructor time
"""

import os
import logging
from typing import Optional

import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from fastapi import HTTPException, status

logger = logging.getLogger("psicosecretary")

ASAAS_PRODUCTION_URL = "https://api.asaas.com/v3"
ASAAS_SANDBOX_URL = "https://api-sandbox.asaas.com/v3"


# -- Retryable exceptions for tenacity --
_RETRYABLE_EXCEPTIONS = (
    httpx.TimeoutException,
    httpx.NetworkError,
    httpx.HTTPStatusError,
)


def _is_retryable_http_status(exc: httpx.HTTPStatusError) -> bool:
    """Only retry on server errors (5xx), not client errors (4xx)."""
    return 500 <= exc.response.status_code < 600


def _retry_predicate(exc: BaseException) -> bool:
    """Retry on timeout, network errors, and 5xx HTTP errors."""
    if isinstance(exc, httpx.HTTPStatusError):
        return _is_retryable_http_status(exc)
    return isinstance(exc, (httpx.TimeoutException, httpx.NetworkError))


class AsaasClient:
    """ASAAS payment gateway REST client."""

    def __init__(self) -> None:
        api_key = os.getenv("ASAAS_API_KEY")
        if not api_key:
            raise ValueError(
                "ASAAS_API_KEY environment variable is not set. "
                "ASAAS integration cannot function without it."
            )
        self.api_key = api_key
        self.sandbox = os.getenv("ASAAS_SANDBOX", "true").lower() == "true"
        self.base_url = ASAAS_SANDBOX_URL if self.sandbox else ASAAS_PRODUCTION_URL
        self.headers = {
            "access_token": self.api_key,
            "Content-Type": "application/json",
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _post(self, endpoint: str, data: dict) -> dict:
        """POST to ASAAS API endpoint with JSON body."""
        url = f"{self.base_url}{endpoint}"
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json=data, headers=self.headers)
            resp.raise_for_status()
            return resp.json()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=2, max=10),
        retry=retry_if_exception_type(_RETRYABLE_EXCEPTIONS),
    )
    async def _get(self, endpoint: str) -> dict:
        """GET from ASAAS API endpoint."""
        url = f"{self.base_url}{endpoint}"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=self.headers)
            resp.raise_for_status()
            return resp.json()

    # ------------------------------------------------------------------
    # Customer management
    # ------------------------------------------------------------------

    async def create_or_find_customer(
        self,
        name: str,
        cpf_cnpj: str,
        email: Optional[str] = None,
        phone: Optional[str] = None,
    ) -> str:
        """
        Find ASAAS customer by CPF/CNPJ, or create if not found.

        Returns the ASAAS customer ID (str).

        Prevents duplicate ASAAS customers per patient.
        """
        # Search by CPF/CNPJ first
        search_result = await self._get(f"/customers?cpfCnpj={cpf_cnpj}")
        customers = search_result.get("data", [])
        if customers:
            customer_id = customers[0]["id"]
            logger.info(
                "Found existing ASAAS customer",
                extra={"customer_id": customer_id, "cpf_cnpj": cpf_cnpj},
            )
            return customer_id

        # Not found -- create new customer
        payload: dict = {
            "name": name,
            "cpfCnpj": cpf_cnpj,
        }
        if email:
            payload["email"] = email
        if phone:
            payload["phone"] = phone

        result = await self._post("/customers", payload)
        customer_id = result["id"]
        logger.info(
            "Created new ASAAS customer",
            extra={"customer_id": customer_id, "cpf_cnpj": cpf_cnpj},
        )
        return customer_id

    # ------------------------------------------------------------------
    # Payment creation
    # ------------------------------------------------------------------

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=2, max=10),
        retry=retry_if_exception_type(_RETRYABLE_EXCEPTIONS),
    )
    async def create_payment(
        self,
        customer_id: str,
        value: float,
        due_date: str,
        billing_type: str = "PIX",
        description: Optional[str] = None,
    ) -> dict:
        """
        Create an ASAAS payment (charge).

        Args:
            customer_id: ASAAS customer ID (str)
            value: Amount to charge (float)
            due_date: Due date in ISO format (YYYY-MM-DD)
            billing_type: "PIX" | "BOLETO" | "CREDIT_CARD"
            description: Optional description for the charge

        Returns:
            dict: ASAAS payment response with id, invoiceUrl, bankSlipUrl, status, etc.

        Raises:
            HTTPException (4xx): If ASAAS returns a client error
            Original exception (5xx/timeout/network): Propagated after retry exhaustion
        """
        payload: dict = {
            "customer": customer_id,
            "billingType": billing_type,
            "value": value,
            "dueDate": due_date,
        }
        if description:
            payload["description"] = description

        try:
            result = await self._post("/payments", payload)
            logger.info(
                "ASAAS payment created",
                extra={
                    "payment_id": result.get("id"),
                    "customer_id": customer_id,
                    "value": value,
                },
            )
            return result
        except httpx.HTTPStatusError as exc:
            if 400 <= exc.response.status_code < 500:
                detail = _extract_asaas_error(exc)
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"ASAAS error creating payment: {detail}",
                )
            raise  # Let tenacity retry 5xx errors

    # ------------------------------------------------------------------
    # PIX QR Code
    # ------------------------------------------------------------------

    async def get_pix_qr_code(self, payment_id: str) -> dict:
        """
        Get PIX QR Code for an existing payment.

        Returns dict with:
            - "encodedImage" (str): Base64-encoded QR code image
            - "payload" (str): PIX copy-and-paste payload
        """
        result = await self._get(f"/payments/{payment_id}/pixQrCode")
        return {
            "encodedImage": result.get("encodedImage"),
            "payload": result.get("payload"),
        }


def _extract_asaas_error(exc: httpx.HTTPStatusError) -> str:
    """Extract a human-readable error message from an ASAAS API error response."""
    try:
        body = exc.response.json()
        errors = body.get("errors", [])
        if errors:
            return "; ".join(
                f"{e.get('code', 'unknown')}: {e.get('description', str(e))}"
                for e in errors
            )
        return body.get("message", str(body))
    except Exception:
        return exc.response.text[:200]
