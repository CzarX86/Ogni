from __future__ import annotations

import hashlib
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple

from app.services.alert_service import send_ops_alert
from app.services.rate_limiter import enforce_rate_limit, RateLimitExceeded
from app.services.supabase import get_supabase_client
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
        self._supabase = None
        self.max_attempts = int(os.getenv("WHATSAPP_OUTBOX_MAX_ATTEMPTS", "5"))
        self.base_retry_seconds = int(os.getenv("WHATSAPP_OUTBOX_BASE_RETRY_SECONDS", "30"))
        self.retry_deadline_seconds = int(os.getenv("WHATSAPP_OUTBOX_RETRY_DEADLINE_SECONDS", "900"))

    @property
    def supabase(self):
        if self._supabase is None:
            self._supabase = get_supabase_client()
        return self._supabase

    @staticmethod
    def _coerce_utc_datetime(value: Any) -> Optional[datetime]:
        if isinstance(value, datetime):
            return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        if isinstance(value, str):
            try:
                dt = datetime.fromisoformat(value)
                return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
            except (ValueError, TypeError):
                return None
        return None

    @staticmethod
    def _extract_tenant_id(instance_name: str, metadata: Optional[Dict[str, Any]]) -> Optional[str]:
        if isinstance(metadata, dict):
            candidate = metadata.get("tenant_id")
            if isinstance(candidate, str) and candidate.strip():
                return candidate.strip()
        if instance_name.startswith("tenant_") and len(instance_name) > len("tenant_"):
            return instance_name[len("tenant_") :]
        return None

    def _notify_dispatch_deadline(
        self,
        *,
        tenant_id: Optional[str],
        message_id: str,
        context_type: str,
        context_id: Optional[str],
        reason: str,
        metadata: Optional[Dict[str, Any]],
    ) -> None:
        """Insert a notification into the clinic_notifications table."""
        if not tenant_id:
            return
        now = _utc_now()
        payload = {
            "tenant_id": tenant_id,
            "title": "Falha no envio pelo WhatsApp",
            "message": "Nao foi possivel concluir o envio dentro do prazo configurado.",
            "type": "whatsapp_dispatch_failed",
            "data": {
                "message_id": message_id,
                "context_type": context_type,
                "context_id": context_id,
                "reason": reason,
                "dispatcher_metadata": metadata or {},
                "status": "unread",
            },
            "read": False,
            "created_at": now,
            "updated_at": now,
        }
        self.supabase.table("clinic_notifications").insert(payload).execute()

    async def _mark_dead_letter(
        self,
        *,
        idempotency_key: str,
        message_id: str,
        attempt_count: int,
        send_sanitized: Dict[str, Any],
        context_type: str,
        context_id: Optional[str],
        instance_name: str,
        metadata: Optional[Dict[str, Any]],
        reason: str,
    ) -> Dict[str, Any]:
        """Update record to dead_letter status, alert ops, notify tenant."""
        self.supabase.table("whatsapp_outbox").update({
            "status": "dead_letter",
            "attempts": attempt_count,
            "last_error": str(send_sanitized.get("error") or reason),
        }).eq("idempotency_key", idempotency_key).execute()

        await send_ops_alert(
            "whatsapp_dead_letter",
            {
                "message_id": message_id,
                "context_type": context_type,
                "context_id": context_id,
                "instance_name": instance_name,
                "error": str(send_sanitized.get("error") or reason),
                "reason": reason,
            },
        )
        tenant_id = self._extract_tenant_id(instance_name, metadata)
        self._notify_dispatch_deadline(
            tenant_id=tenant_id,
            message_id=message_id,
            context_type=context_type,
            context_id=context_id,
            reason=reason,
            metadata=metadata,
        )
        return {
            "ok": False,
            "queued_retry": False,
            "message_id": message_id,
            "status": "dead_letter",
            "result": send_sanitized,
        }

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
        """Idempotent send with PostgreSQL persistence and retry scheduling."""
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

        # Idempotency check via PostgreSQL (whatsapp_outbox.idempotency_key unique index)
        existing = self.supabase.table("whatsapp_outbox") \
            .select("*") \
            .eq("idempotency_key", idempotency_key) \
            .execute()

        if existing.data:
            data = existing.data[0]
            status = str(data.get("status", ""))
            if status in {"sent", "delivered", "read"}:
                return {
                    "ok": True,
                    "deduplicated": True,
                    "message_id": message_id,
                    "status": status,
                    "provider_message_id": data.get("provider_message_id"),
                }
            if status == "dead_letter":
                last_error = data.get("last_error")
                return {
                    "ok": False,
                    "queued_retry": False,
                    "message_id": message_id,
                    "status": "dead_letter",
                    "result": {"error": str(last_error or "dead_letter")},
                }

        existing_data = existing.data[0] if existing.data else {}
        current_attempt_count = int(existing_data.get("attempts", 0))
        created_at_str = existing_data.get("created_at") if isinstance(existing_data, dict) else None
        created_at = self._coerce_utc_datetime(created_at_str) or now
        retry_deadline_at = created_at + timedelta(seconds=self.retry_deadline_seconds)

        if retry_deadline_at <= now:
            return await self._mark_dead_letter(
                idempotency_key=idempotency_key,
                message_id=message_id,
                attempt_count=current_attempt_count,
                send_sanitized={"error": "Retry deadline exceeded."},
                context_type=context_type,
                context_id=context_id,
                instance_name=instance_name,
                metadata=metadata,
                reason="retry_deadline_exceeded",
            )

        # Extract tenant identity from instance_name (convention: tenant_<uuid>)
        tenant_id = self._extract_tenant_id(instance_name, metadata)
        patient_id = metadata.get("patient_id") if isinstance(metadata, dict) else None

        # Build upsert payload — omit psychologist_id when None (auth OTP, etc.)
        outbox_payload: Dict[str, Any] = {
            "idempotency_key": idempotency_key,
            "instance_name": instance_name,
            "number": number,
            "body": text,
            "status": "pending",
            "attempts": current_attempt_count,
            "max_attempts": self.max_attempts,
            "context_type": context_type,
            "context_id": context_id,
            "metadata": metadata or {},
        }
        if tenant_id is not None:
            outbox_payload["psychologist_id"] = tenant_id
        if patient_id is not None:
            outbox_payload["patient_id"] = patient_id

        # Upsert with idempotency_key dedup — insert or update
        try:
            self.supabase.table("whatsapp_outbox").upsert(
                outbox_payload, on_conflict="idempotency_key"
            ).execute()
        except Exception as exc:
            logger.error("Failed to upsert whatsapp_outbox: %s", exc)
            return {
                "ok": False,
                "queued_retry": False,
                "message_id": message_id,
                "status": "persistence_error",
                "result": {"error": str(exc), "status_code": 500},
            }

        # Atomically claim the message for dispatching — prevents duplicate sends
        # from concurrent requests with the same idempotency_key
        try:
            claim = self.supabase.table("whatsapp_outbox") \
                .update({"status": "dispatching"}) \
                .eq("idempotency_key", idempotency_key) \
                .in_("status", ["pending", "retrying"]) \
                .execute()
        except Exception as exc:
            logger.error("Failed to claim whatsapp_outbox row: %s", exc)
            return {
                "ok": False,
                "queued_retry": False,
                "message_id": message_id,
                "status": "claim_error",
                "result": {"error": str(exc), "status_code": 500},
            }

        if not claim.data:
            return {
                "ok": False,
                "queued_retry": False,
                "message_id": message_id,
                "status": "already_claimed",
                "result": {"error": "Message already claimed for dispatch"},
            }

        send_result = await whatsapp_service.send_message(instance_name, number, text)
        send_sanitized = sanitize_whatsapp_result(send_result)
        provider_message_id = _extract_provider_message_id(send_result)

        if "error" not in send_result:
            self.supabase.table("whatsapp_outbox").update({
                "status": "sent",
                "attempts": current_attempt_count + 1,
                "provider_message_id": provider_message_id,
            }).eq("idempotency_key", idempotency_key).execute()
            return {
                "ok": True,
                "deduplicated": False,
                "message_id": message_id,
                "status": "sent",
                "provider_message_id": provider_message_id,
                "result": send_sanitized,
            }

        retryable = _is_retryable_error(send_result)
        attempt_count = current_attempt_count + 1
        if retryable and attempt_count < self.max_attempts:
            next_retry = _utc_now() + timedelta(seconds=self.base_retry_seconds * (2 ** (attempt_count - 1)))
            if next_retry < retry_deadline_at:
                self.supabase.table("whatsapp_outbox").update({
                    "status": "retrying",
                    "attempts": attempt_count,
                    "last_error": str(send_result.get("error")),
                    "next_retry_at": next_retry.isoformat(),
                }).eq("idempotency_key", idempotency_key).execute()
                return {
                    "ok": False,
                    "queued_retry": True,
                    "message_id": message_id,
                    "status": "retrying",
                    "result": send_sanitized,
                }
            return await self._mark_dead_letter(
                idempotency_key=idempotency_key,
                message_id=message_id,
                attempt_count=attempt_count,
                send_sanitized=send_sanitized,
                context_type=context_type,
                context_id=context_id,
                instance_name=instance_name,
                metadata=metadata,
                reason="retry_deadline_exceeded",
            )

        return await self._mark_dead_letter(
            idempotency_key=idempotency_key,
            message_id=message_id,
            attempt_count=attempt_count,
            send_sanitized=send_sanitized,
            context_type=context_type,
            context_id=context_id,
            instance_name=instance_name,
            metadata=metadata,
            reason="max_attempts_exhausted",
        )

    async def process_retry_queue(self, limit: int = 30) -> Dict[str, Any]:
        """Find retryable outbox messages and attempt re-send."""
        now = _utc_now()
        # Include NULL next_retry_at (freshly enqueued messages without scheduled retry)
        result = self.supabase.table("whatsapp_outbox") \
            .select("*") \
            .in_("status", ["retrying", "pending"]) \
            .or_("next_retry_at.is.null,next_retry_at.lte." + now.isoformat()) \
            .limit(limit) \
            .execute()

        processed = 0
        sent = 0
        dead = 0
        for data in result.data:
            processed += 1
            send_result = await self.send_text_reliable(
                instance_name=str(data.get("instance_name", "")),
                number=str(data.get("number", "")),
                text=str(data.get("body", "")),
                idempotency_key=str(data.get("idempotency_key", "")),
                context_type=str(data.get("context_type", "unknown")),
                context_id=data.get("context_id"),
                metadata=data.get("metadata") if isinstance(data.get("metadata"), dict) else None,
            )
            if send_result.get("status") == "sent":
                sent += 1
            if send_result.get("status") == "dead_letter":
                dead += 1

        return {"processed": processed, "sent": sent, "dead_letter": dead}

    def process_webhook_event(self, payload: Dict[str, Any]) -> dict:
        """Process webhook events from Evolution API and update message status.

        Returns dict with "updated" count of status-updated outbox rows.

        NOTE: This method may be redundant — whatsapp.py:whatsapp_webhook() handles
        the same webhook events via WEBHOOK_STATUS_MAP and dedicated _process_webhook_*
        functions. The fragment-matching heuristic here (e.g., "READ" in event_name)
        is more fragile than the exact-match approach in whatsapp.py. Prefer the
        whatsapp.py path for webhook handling.
        """
        now = _utc_now()
        event = payload if isinstance(payload, dict) else {}
        event_name = str(event.get("event") or event.get("type") or "").upper()
        logger.info("Webhook event received: %s", event_name)

        updated = 0
        data = event.get("data") if isinstance(event.get("data"), dict) else event

        key = data.get("key") if isinstance(data.get("key"), dict) else {}
        provider_message_id = key.get("id") if isinstance(key.get("id"), str) else None
        if provider_message_id:
            query_result = self.supabase.table("whatsapp_outbox") \
                .select("id") \
                .eq("provider_message_id", provider_message_id) \
                .execute()

            if "READ" in event_name:
                new_status = "read"
            elif "DELIVERY" in event_name:
                new_status = "delivered"
            elif "SERVER" in event_name or "SENT" in event_name:
                new_status = "sent"
            else:
                # Generic inbound events with matching key treated as delivered
                new_status = "delivered"

            for row in query_result.data:
                self.supabase.table("whatsapp_outbox") \
                    .update({"status": new_status}) \
                    .eq("id", row["id"]) \
                    .execute()
                updated += 1

        return {"updated": updated}


whatsapp_dispatcher = WhatsAppDispatcher()
