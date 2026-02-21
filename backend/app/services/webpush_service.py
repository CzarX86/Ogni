from __future__ import annotations

import json
import os
from typing import Any, Dict

try:
    from pywebpush import WebPushException, webpush
except Exception:  # pragma: no cover
    WebPushException = Exception  # type: ignore[assignment]
    webpush = None  # type: ignore[assignment]


class WebPushService:
    def __init__(self) -> None:
        self.public_key = (os.getenv("WEBPUSH_VAPID_PUBLIC_KEY") or "").strip()
        self.private_key = (os.getenv("WEBPUSH_VAPID_PRIVATE_KEY") or "").strip()
        self.subject = (os.getenv("WEBPUSH_VAPID_SUBJECT") or "mailto:ops@psicosecretary.com").strip()

    def is_enabled(self) -> bool:
        return bool(self.public_key and self.private_key and webpush is not None)

    def send_notification(
        self,
        *,
        subscription_info: Dict[str, Any],
        title: str,
        body: str,
        data: Dict[str, Any] | None = None,
        ttl_seconds: int = 600,
    ) -> Dict[str, Any]:
        if not self.is_enabled():
            return {
                "ok": False,
                "error": "webpush_disabled",
                "detail": "Web Push disabled or pywebpush not installed.",
            }

        payload = {
            "title": str(title or "PsicoSecretary"),
            "body": str(body or ""),
            "data": data or {},
        }
        try:
            webpush(
                subscription_info=subscription_info,
                data=json.dumps(payload, ensure_ascii=False),
                vapid_private_key=self.private_key,
                vapid_claims={"sub": self.subject},
                ttl=max(60, int(ttl_seconds or 600)),
            )
            return {"ok": True}
        except WebPushException as exc:  # pragma: no cover
            status_code = None
            response = getattr(exc, "response", None)
            if response is not None:
                status_code = getattr(response, "status_code", None)
            return {
                "ok": False,
                "error": "webpush_send_failed",
                "status_code": status_code,
                "detail": str(exc),
            }
        except Exception as exc:  # pragma: no cover
            return {"ok": False, "error": "webpush_unexpected_error", "detail": str(exc)}


webpush_service = WebPushService()
