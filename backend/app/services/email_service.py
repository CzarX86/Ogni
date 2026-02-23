from __future__ import annotations

import logging
import os
from typing import Any, Dict, Optional

import httpx

logger = logging.getLogger("ogni")


class EmailService:
    def __init__(self) -> None:
        self.provider = (os.getenv("EMAIL_PROVIDER") or "resend").strip().lower()
        self.resend_api_key = (os.getenv("RESEND_API_KEY") or "").strip()
        self.resend_from = (os.getenv("RESEND_FROM") or "").strip()
        self.timeout_seconds = float(os.getenv("EMAIL_API_TIMEOUT", "10"))

    def is_enabled(self) -> bool:
        if self.provider == "resend":
            return bool(self.resend_api_key and self.resend_from)
        return False

    async def send_email(
        self,
        *,
        to: str,
        subject: str,
        text: str,
        html: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if self.provider != "resend":
            return {"ok": False, "status_code": 503, "error": "Email provider not configured."}
        if not self.is_enabled():
            return {"ok": False, "status_code": 503, "error": "Envio de e-mail indisponível. Configure RESEND_API_KEY e RESEND_FROM."}

        payload: Dict[str, Any] = {
            "from": self.resend_from,
            "to": [to],
            "subject": subject,
            "text": text,
        }
        if html:
            payload["html"] = html
        if metadata:
            payload["tags"] = [{"name": k[:32], "value": str(v)[:128]} for k, v in metadata.items()]

        headers = {
            "Authorization": f"Bearer {self.resend_api_key}",
            "Content-Type": "application/json",
        }
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                resp = await client.post("https://api.resend.com/emails", json=payload, headers=headers)
                if resp.status_code >= 400:
                    try:
                        data = resp.json()
                    except Exception:
                        data = {"detail": resp.text[:220]}
                    return {"ok": False, "status_code": resp.status_code, "error": data.get("message") or data.get("detail") or "Falha ao enviar e-mail."}
                return {"ok": True, "status_code": resp.status_code, "result": resp.json() if resp.content else {}}
        except Exception as exc:
            logger.exception("Email send failed: %s", exc)
            return {"ok": False, "status_code": 503, "error": "Falha ao enviar e-mail no momento."}


email_service = EmailService()

