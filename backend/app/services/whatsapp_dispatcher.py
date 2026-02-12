from __future__ import annotations

import hashlib
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple

from app.services.alert_service import send_ops_alert
from app.services.firebase import get_firestore_client
from app.services.rate_limiter import enforce_rate_limit, RateLimitExceeded
from app.services.whatsapp_service import whatsapp_service

logger = logging.getLogger("psicosecretary")


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _idempotency_id(raw: str) -> str:
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"msg_{digest[:40]}"


def _extract_provider_message_id(send_result: Dict[str, Any]) -> Optional[str]:
    key = send_result.get("key") if isinstance(send_result, dict) else None
    if isinstance(key, dict):
        msg_id = key.get("id")
        if isinstance(msg_id, str) and msg_id.strip():
            return msg_id.strip()
    return None


def _is_retryable_error(send_result: Dict[str, Any]) -> bool:
    status_code = send_result.get("status_code")
    if isinstance(status_code, int):
        return status_code >= 500 or status_code in {408, 429}
    return True


def sanitize_whatsapp_result(result: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(result, dict):
        return {"raw": str(result)[:200]}
    key = result.get("key") if isinstance(result.get("key"), dict) else {}
    return {
        "status": result.get("status"),
        "status_code": result.get("status_code"),
        "messageType": result.get("messageType"),
        "provider_message_id": key.get("id"),
        "remoteJid": key.get("remoteJid"),
        "error": result.get("error"),
    }


class WhatsAppDispatcher:
    def __init__(self) -> None:
        self.db = get_firestore_client()
        self.max_attempts = int(os.getenv("WHATSAPP_OUTBOX_MAX_ATTEMPTS", "5"))
        self.base_retry_seconds = int(os.getenv("WHATSAPP_OUTBOX_BASE_RETRY_SECONDS", "30"))

    def _message_ref(self, message_id: str):
        return self.db.collection("whatsapp_messages").document(message_id)

    async def send_text_reliable(
        self,
        *,
        instance_name: str,
        number: str,
        text: str,
        idempotency_key: str,
        context_type: str,
        context_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Idempotent send with persistence and retry scheduling."""
        now = _utc_now()

        try:
            enforce_rate_limit(
                "wa_send_instance",
                instance_name,
                int(os.getenv("WHATSAPP_SEND_MAX_PER_INSTANCE_PER_MIN", "180")),
                60,
            )
            enforce_rate_limit(
                "wa_send_number",
                f"{instance_name}:{number}",
                int(os.getenv("WHATSAPP_SEND_MAX_PER_NUMBER_PER_MIN", "20")),
                60,
            )
        except RateLimitExceeded as exc:
            return {
                "ok": False,
                "queued_retry": False,
                "message_id": _idempotency_id(idempotency_key),
                "status": "rate_limited",
                "result": {"error": f"Rate limited. Retry in {exc.retry_after_seconds}s", "status_code": 429},
            }

        message_id = _idempotency_id(idempotency_key)
        ref = self._message_ref(message_id)
        existing = ref.get()
        if existing.exists:
            data = existing.to_dict() or {}
            status = str(data.get("status", ""))
            if status in {"sent_pending_ack", "delivered", "read"}:
                return {
                    "ok": True,
                    "deduplicated": True,
                    "message_id": message_id,
                    "status": status,
                    "provider_message_id": data.get("provider_message_id"),
                }

        payload = {
            "number": number,
            "text": text,
        }
        base_doc = {
            "id": message_id,
            "idempotency_key": idempotency_key,
            "instance_name": instance_name,
            "payload": payload,
            "context_type": context_type,
            "context_id": context_id,
            "metadata": metadata or {},
            "attempt_count": 0,
            "max_attempts": self.max_attempts,
            "status": "created",
            "created_at": now,
            "updated_at": now,
            "next_attempt_at": now,
        }
        ref.set(base_doc, merge=True)

        send_result = await whatsapp_service.send_message(instance_name, number, text)
        send_sanitized = sanitize_whatsapp_result(send_result)
        provider_message_id = _extract_provider_message_id(send_result)

        if "error" not in send_result:
            ref.set(
                {
                    "status": "sent_pending_ack",
                    "attempt_count": int((existing.to_dict() or {}).get("attempt_count", 0)) + 1 if existing.exists else 1,
                    "provider_message_id": provider_message_id,
                    "last_result": send_sanitized,
                    "updated_at": _utc_now(),
                    "sent_at": _utc_now(),
                },
                merge=True,
            )
            return {
                "ok": True,
                "deduplicated": False,
                "message_id": message_id,
                "status": "sent_pending_ack",
                "provider_message_id": provider_message_id,
                "result": send_sanitized,
            }

        retryable = _is_retryable_error(send_result)
        attempt_count = int((existing.to_dict() or {}).get("attempt_count", 0)) + 1 if existing.exists else 1
        if retryable and attempt_count < self.max_attempts:
            next_retry = _utc_now() + timedelta(seconds=self.base_retry_seconds * (2 ** (attempt_count - 1)))
            ref.set(
                {
                    "status": "retry_scheduled",
                    "attempt_count": attempt_count,
                    "last_error": str(send_result.get("error")),
                    "last_result": send_sanitized,
                    "next_attempt_at": next_retry,
                    "updated_at": _utc_now(),
                },
                merge=True,
            )
            return {
                "ok": False,
                "queued_retry": True,
                "message_id": message_id,
                "status": "retry_scheduled",
                "result": send_sanitized,
            }

        ref.set(
            {
                "status": "dead_letter",
                "attempt_count": attempt_count,
                "last_error": str(send_result.get("error")),
                "last_result": send_sanitized,
                "updated_at": _utc_now(),
            },
            merge=True,
        )
        await send_ops_alert(
            "whatsapp_dead_letter",
            {
                "message_id": message_id,
                "context_type": context_type,
                "context_id": context_id,
                "instance_name": instance_name,
                "error": str(send_result.get("error")),
            },
        )
        return {
            "ok": False,
            "queued_retry": False,
            "message_id": message_id,
            "status": "dead_letter",
            "result": send_sanitized,
        }

    async def process_retry_queue(self, limit: int = 30) -> Dict[str, Any]:
        now = _utc_now()
        docs = self.db.collection("whatsapp_messages").where("status", "==", "retry_scheduled").limit(max(limit, 1)).stream()

        processed = 0
        sent = 0
        dead = 0
        for doc in docs:
            data = doc.to_dict() or {}
            next_attempt_at = data.get("next_attempt_at")
            if isinstance(next_attempt_at, datetime):
                candidate = next_attempt_at if next_attempt_at.tzinfo else next_attempt_at.replace(tzinfo=timezone.utc)
                if candidate > now:
                    continue
            processed += 1
            result = await self.send_text_reliable(
                instance_name=str(data.get("instance_name", "")),
                number=str((data.get("payload") or {}).get("number", "")),
                text=str((data.get("payload") or {}).get("text", "")),
                idempotency_key=str(data.get("idempotency_key", doc.id)),
                context_type=str(data.get("context_type", "unknown")),
                context_id=data.get("context_id"),
                metadata=data.get("metadata") if isinstance(data.get("metadata"), dict) else None,
            )
            if result.get("status") == "sent_pending_ack":
                sent += 1
            if result.get("status") == "dead_letter":
                dead += 1

        return {"processed": processed, "sent": sent, "dead_letter": dead}

    def process_webhook_event(self, payload: Dict[str, Any]) -> Tuple[int, int]:
        """Stores events and updates message status by provider message id.

        Returns (stored_events, updated_messages).
        """
        now = _utc_now()
        event_id = hashlib.sha256(str(payload).encode("utf-8")).hexdigest()
        self.db.collection("whatsapp_events").document(event_id).set(
            {
                "id": event_id,
                "payload": payload,
                "created_at": now,
            },
            merge=True,
        )

        updated = 0
        event = payload if isinstance(payload, dict) else {}
        event_name = str(event.get("event") or event.get("type") or "").upper()
        data = event.get("data") if isinstance(event.get("data"), dict) else event

        key = data.get("key") if isinstance(data.get("key"), dict) else {}
        provider_message_id = key.get("id") if isinstance(key.get("id"), str) else None
        if provider_message_id:
            query = self.db.collection("whatsapp_messages").where("provider_message_id", "==", provider_message_id).limit(5).stream()
            for doc in query:
                if "READ" in event_name:
                    new_status = "read"
                elif "DELIVERY" in event_name:
                    new_status = "delivered"
                elif "SERVER" in event_name or "SENT" in event_name:
                    new_status = "sent_pending_ack"
                else:
                    # generic inbound events that include the same key are treated as delivered.
                    new_status = "delivered"
                doc.reference.set({"status": new_status, "updated_at": now, "last_event": event_name}, merge=True)
                updated += 1

        return 1, updated


whatsapp_dispatcher = WhatsAppDispatcher()
