from __future__ import annotations
"""
Webhook API endpoints for handling external service callbacks.

This module provides webhook handlers for the Evolution API, including signature
verification and payload processing for WhatsApp events.
"""

    """
    Verify the authenticity of a webhook request using HMAC-SHA256 signature.
    
    Validates incoming webhook signatures against a secret key stored in environment
    variables. Supports graceful fallback when no secret is configured.
    
    Args:
        raw: The raw request body bytes to verify.
        signature: The signature string from webhook headers, may include 'sha256=' prefix.
    
    Returns:
        bool: True if signature is valid or no secret is configured, False otherwise.
    """


) -> Dict[str, Any]:
    """
    Handle incoming Evolution API webhook events for WhatsApp messages.
    
    Receives and processes webhook payloads from the Evolution API, validates
    request authenticity via HMAC signatures, and dispatches events to the
    WhatsApp service handler.
    
    Args:
        request: The FastAPI request object containing the raw payload body.
        x_hub_signature_256: Optional signature header from Facebook/Meta format.
        x_evolution_signature: Optional signature header from Evolution API format.
    
    Returns:
        dict: Response containing:
            - ok (bool): Success status of the operation.
            - stored_events (int): Number of new events stored.
            - updated_messages (int): Number of messages updated.
    
        "ok": True,
    """Webhook handlers for external services (Evolution API / WhatsApp).

    This module exposes endpoints used by the Evolution/WhatsApp integration
    to deliver incoming events to the application. It performs HMAC-SHA256
    signature verification against the ``EVOLUTION_WEBHOOK_SECRET`` environment
    variable when configured, parses the JSON payload, and delegates event
    processing to ``whatsapp_dispatcher``.

    The primary endpoint is ``POST /webhooks/evolution`` which returns a small
    JSON object describing how many events were stored/updated during processing.
    """

    from __future__ import annotations

    import hashlib
    import hmac
    import json
    import os
    from typing import Any, Dict

    from fastapi import APIRouter, Header, HTTPException, Request

    from app.services.whatsapp_dispatcher import whatsapp_dispatcher

    router = APIRouter(prefix="/webhooks", tags=["webhooks"])


    def _verify_signature(raw: bytes, signature: str) -> bool:
        """Verify HMAC-SHA256 signature for incoming webhook.

        If ``EVOLUTION_WEBHOOK_SECRET`` is not configured the function will
        return ``True`` to allow insecure testing environments. If a secret is
        configured the provided ``signature`` header must match the computed
        HMAC (the header may be prefixed with ``sha256=``).

        Args:
            raw: Raw request body bytes.
            signature: Signature header value from the request.

        Returns:
            True when signature is valid or secret is absent, False otherwise.
        """
        secret = (os.getenv("EVOLUTION_WEBHOOK_SECRET") or "").strip()
        if not secret:
            return True
        if not signature:
            return False

        expected = hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
        candidate = signature.strip().lower().removeprefix("sha256=")
        return hmac.compare_digest(expected, candidate)


    @router.post("/evolution")
    async def evolution_webhook(
        request: Request,
        x_hub_signature_256: str | None = Header(default=None),
        x_evolution_signature: str | None = Header(default=None),
    ):
        """Receive and process an Evolution API webhook payload.

        The endpoint verifies the request signature, decodes the JSON body and
        forwards the payload to the internal ``whatsapp_dispatcher`` for processing.

        Args:
            request: FastAPI request instance (used to access the raw body).
            x_hub_signature_256: Optional signature header (Meta/Facebook style).
            x_evolution_signature: Optional alternate signature header.

        Returns:
            A dict with keys ``ok``, ``stored_events`` and ``updated_messages``.

        Raises:
            HTTPException: 401 when signature verification fails.
            HTTPException: 400 when JSON payload is invalid.
        """
        raw = await request.body()
        signature = x_hub_signature_256 or x_evolution_signature or ""
        if not _verify_signature(raw, signature):
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

        try:
            payload: Dict[str, Any] = json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON")

        stored, updated = whatsapp_dispatcher.process_webhook_event(payload)
        return {
            "ok": True,
            "stored_events": stored,
            "updated_messages": updated,
        }
