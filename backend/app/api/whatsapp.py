


from fastapi import APIRouter, HTTPException, Depends, Header, Request
from app.services.whatsapp_service import whatsapp_service
from app.services.auth import get_current_user, get_psychologist_id
from app.services.whatsapp_qr import normalize_qr_payload
from app.services.whatsapp_errors import humanize_whatsapp_error
from app.services.supabase import get_supabase_client
from pydantic import BaseModel
from typing import Dict, Any, Optional
from datetime import datetime, timezone
import hashlib
import hmac
import logging
import os
"""WhatsApp instance management endpoints.

Expose tenant-scoped endpoints to inspect, connect and disconnect a WhatsApp
instance used by the application. The handlers translate provider errors
using ``humanize_whatsapp_error`` and persist a small state snapshot under
the psychologist's settings for UI consumption.
"""

router = APIRouter(prefix="/whatsapp", tags=["whatsapp"])
logger = logging.getLogger("psicosecretary")

# ---------------------------------------------------------------------------
# Validation constants
# ---------------------------------------------------------------------------

VALID_EVENT_TYPES = {
    "confirmacao", "lembrete_24h", "lembrete_1h",
    "boas_vindas", "lembrete_pagamento", "custom",
}
DEFAULT_EVENT_TYPES = {
    "confirmacao", "lembrete_24h", "lembrete_1h",
    "boas_vindas", "lembrete_pagamento",
}
VALID_TRIGGER_MOMENTS = {"agendamento", "confirmacao", "ambos"}
DEFAULT_WHATSAPP_SETTINGS = {
    "confirmations_enabled": True,
    "reminders_24h_enabled": True,
    "reminders_1h_enabled": False,
    "trigger_moment": "ambos",
}

# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------


class TemplateCreate(BaseModel):
    event_type: str
    body: str
    is_active: bool = True


class TemplateUpdate(BaseModel):
    event_type: Optional[str] = None
    body: Optional[str] = None
    is_active: Optional[bool] = None


class WhatsAppSettingsUpdate(BaseModel):
    confirmations_enabled: Optional[bool] = None
    reminders_24h_enabled: Optional[bool] = None
    reminders_1h_enabled: Optional[bool] = None
    trigger_moment: Optional[str] = None


class ChatSendRequest(BaseModel):
    patient_id: str
    body: str


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _verify_webhook_signature(body: bytes, signature_header: Optional[str]) -> bool:
    """Verify HMAC-SHA256 webhook signature from Evolution API."""
    secret = os.getenv("EVOLUTION_WEBHOOK_SECRET", "").encode("utf-8")
    if not secret or not signature_header:
        return False
    expected = hmac.new(secret, body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header)


def _is_not_found(result: Dict[str, Any]) -> bool:
    """Return True when the provider result represents a 404 / not found.

    The provider may return an ``error`` dict and/or ``status_code``; this
    helper centralizes the not-found detection logic for the module.
    """
    return result.get("status_code") == 404

def _is_already_exists(result: Dict[str, Any]) -> bool:
    """
    Check if the error in the result indicates that a resource already exists.

    Determines if the given result contains an "already exists" error by checking
    the error message or HTTP status code.

    Args:
        result: A dictionary containing the response result, which may include
                "error" and "status_code" keys.

    Returns:
        bool: True if the result indicates a resource already exists (based on
              error message containing both "already" and "exist", or status code
              409). False otherwise.
    """
    message = str(result.get("error", "")).lower()
    return "already" in message and "exist" in message or result.get("status_code") == 409

def _persist_whatsapp_snapshot(
    user: Dict[str, Any],
    *,
    state: str,
    exists: bool,
    extra: Dict[str, Any] | None = None,
) -> None:
    """Persist a small snapshot of the WhatsApp instance state into PostgreSQL.

    The snapshot is stored under the psychologist document in
    ``settings.whatsapp`` and contains the instance name, state, existence
    boolean and a last updated timestamp. Any extra information can be
    provided via ``extra`` and will be merged into the snapshot.

    Args:
        user: Authenticated user dict (expects a ``uid`` key).
        state: Logical state string (e.g., 'connecting', 'open', 'closed').
        exists: Whether the instance exists in the provider.
        extra: Optional dict with additional fields to persist.
    """
    uid = str(user.get("uid") or "").strip()
    if not uid:
        return

    snapshot: Dict[str, Any] = {
        "instance_name": f"tenant_{uid}",
        "state": str(state or "unknown"),
        "exists": bool(exists),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    if isinstance(extra, dict):
        snapshot.update(extra)

    try:
        supabase = get_supabase_client()
        result = supabase.table("psychologists").select("settings").eq("id", uid).execute()
        if not result.data:
            logger.warning("Psychologist not found for uid=%s", uid)
            return

        current_settings = result.data[0].get("settings", {}) or {}
        current_settings["whatsapp"] = snapshot
        supabase.table("psychologists").update({
            "settings": current_settings,
        }).eq("id", uid).execute()
    except Exception:
        logger.exception("Failed to persist whatsapp snapshot to PostgreSQL for uid=%s", uid)

@router.get("/status")
async def get_status(user = Depends(get_current_user)):
    """Checks the connection status of the user's WhatsApp instance."""
    instance_name = f"tenant_{user['uid']}"
    result = await whatsapp_service.get_instance_status(instance_name)
    if "error" in result:
        if _is_not_found(result):
            _persist_whatsapp_snapshot(user, state="closed", exists=False)
            return {"instance": {"instanceName": instance_name, "state": "closed"}, "exists": False}
        status_code, detail = humanize_whatsapp_error(result, operation="status")
        raise HTTPException(status_code=status_code, detail=detail)
    state = str((result.get("instance") or {}).get("state") or "unknown")
    _persist_whatsapp_snapshot(user, state=state, exists=True)
    return result

@router.post("/connect")
async def connect(user = Depends(get_current_user)):
    """Creates an instance and returns the connection QR code."""
    instance_name = f"tenant_{user['uid']}"

    # Try to create instance first
    create_result = await whatsapp_service.create_instance(instance_name)
    create_failed = "error" in create_result and not _is_already_exists(create_result)

    # Then get connection status/QR
    status = await whatsapp_service.get_instance_status(instance_name)
    if "error" in status:
        if _is_not_found(status):
            # Instance may still be initializing; try to fetch QR directly
            qr_result = await whatsapp_service.get_qr_code(instance_name)
            if "error" in qr_result:
                if create_failed:
                    status_code, detail = humanize_whatsapp_error(create_result, operation="connect")
                    raise HTTPException(status_code=status_code, detail=detail)
                status_code, detail = humanize_whatsapp_error(qr_result, operation="connect")
                raise HTTPException(status_code=status_code, detail=detail)
            _persist_whatsapp_snapshot(
                user,
                state="connecting",
                exists=True,
                extra={"last_qr_requested_at": datetime.now(timezone.utc).isoformat()},
            )
            return normalize_qr_payload(qr_result)
        status_code, detail = humanize_whatsapp_error(status, operation="status")
        raise HTTPException(status_code=status_code, detail=detail)
    instance_state = status.get("instance", {}).get("state")

    if instance_state == "open":
        _persist_whatsapp_snapshot(
            user,
            state="open",
            exists=True,
            extra={"connected_at": datetime.now(timezone.utc).isoformat()},
        )
        return {"status": "connected", "message": "WhatsApp is already connected."}

    # Get QR code
    qr_result = await whatsapp_service.get_qr_code(instance_name)
    if "error" in qr_result:
        if create_failed:
            status_code, detail = humanize_whatsapp_error(create_result, operation="connect")
            raise HTTPException(status_code=status_code, detail=detail)
        status_code, detail = humanize_whatsapp_error(qr_result, operation="connect")
        raise HTTPException(status_code=status_code, detail=detail)
    _persist_whatsapp_snapshot(
        user,
        state="connecting",
        exists=True,
        extra={"last_qr_requested_at": datetime.now(timezone.utc).isoformat()},
    )
    return normalize_qr_payload(qr_result)

@router.post("/disconnect")
async def disconnect(user = Depends(get_current_user)):
    """Logs out from the WhatsApp instance."""
    instance_name = f"tenant_{user['uid']}"
    result = await whatsapp_service.logout_instance(instance_name)
    if "error" in result:
        if _is_not_found(result):
            _persist_whatsapp_snapshot(
                user,
                state="closed",
                exists=False,
                extra={"disconnected_at": datetime.now(timezone.utc).isoformat()},
            )
            return {"message": "Instance not found; treated as disconnected."}
        status_code, detail = humanize_whatsapp_error(result, operation="disconnect")
        raise HTTPException(status_code=status_code, detail=detail)
    _persist_whatsapp_snapshot(
        user,
        state="closed",
        exists=False,
        extra={"disconnected_at": datetime.now(timezone.utc).isoformat()},
    )
    return {"message": "WhatsApp disconnected."}


# ---------------------------------------------------------------------------
# Templates CRUD
# ---------------------------------------------------------------------------


@router.get("/templates")
async def list_templates(
    event_type: Optional[str] = None,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """List message templates for the current psychologist.

    Optional ``event_type`` query parameter filters by event type.
    """
    supabase = get_supabase_client()
    query = (
        supabase.table("message_templates")
        .select("*")
        .eq("psychologist_id", psychologist_id)
    )
    if event_type:
        query = query.eq("event_type", event_type)
    result = query.order("created_at", desc=True).execute()
    return result.data


@router.post("/templates", status_code=201)
async def create_template(
    body: TemplateCreate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """Create a new message template."""
    if body.event_type not in VALID_EVENT_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"event_type deve ser um de: {', '.join(sorted(VALID_EVENT_TYPES))}",
        )
    if not body.body.strip():
        raise HTTPException(status_code=422, detail="body nao pode estar vazio")

    supabase = get_supabase_client()
    result = (
        supabase.table("message_templates")
        .insert({
            "psychologist_id": psychologist_id,
            "event_type": body.event_type,
            "body": body.body.strip(),
            "is_active": body.is_active,
        })
        .execute()
    )
    return result.data[0] if result.data else {}


@router.put("/templates/{template_id}")
async def update_template(
    template_id: str,
    body: TemplateUpdate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """Update an existing message template.

    Only provided fields are updated. Returns 404 if the template is not
    found or does not belong to the current psychologist.
    """
    if body.event_type is not None and body.event_type not in VALID_EVENT_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"event_type deve ser um de: {', '.join(sorted(VALID_EVENT_TYPES))}",
        )
    if body.body is not None and not body.body.strip():
        raise HTTPException(status_code=422, detail="body nao pode estar vazio")

    update_data = {k: v for k, v in body.model_dump(exclude_none=True).items()}
    if not update_data:
        raise HTTPException(status_code=400, detail="Nenhum campo para atualizar")
    if "body" in update_data:
        update_data["body"] = update_data["body"].strip()

    supabase = get_supabase_client()
    result = (
        supabase.table("message_templates")
        .update(update_data)
        .eq("id", template_id)
        .eq("psychologist_id", psychologist_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Template nao encontrado")
    return result.data[0]


@router.delete("/templates/{template_id}")
async def delete_template(
    template_id: str,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """Delete a message template.

    Default templates (confirmacao, lembrete_24h, lembrete_1h, boas_vindas,
    lembrete_pagamento) cannot be deleted — use ``is_active=false`` instead.
    Returns 404 if not found, 403 if default.
    """
    supabase = get_supabase_client()

    existing = (
        supabase.table("message_templates")
        .select("event_type")
        .eq("id", template_id)
        .eq("psychologist_id", psychologist_id)
        .execute()
    )
    if not existing.data:
        raise HTTPException(status_code=404, detail="Template nao encontrado")

    if existing.data[0].get("event_type") in DEFAULT_EVENT_TYPES:
        raise HTTPException(
            status_code=403,
            detail="Templates padrao nao podem ser excluidos. Use is_active=false para desativar.",
        )

    supabase.table("message_templates").delete().eq("id", template_id).eq(
        "psychologist_id", psychologist_id
    ).execute()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Settings endpoints
# ---------------------------------------------------------------------------


@router.get("/settings")
async def get_whatsapp_settings(
    psychologist_id: str = Depends(get_psychologist_id),
):
    """Read WhatsApp notification settings for the current psychologist.

    Returns defaults merged with stored preferences from
    ``psychologists.settings.whatsapp``.
    """
    supabase = get_supabase_client()
    result = (
        supabase.table("psychologists")
        .select("settings")
        .eq("id", psychologist_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Psicologo nao encontrado")

    current_settings = result.data[0].get("settings", {}) or {}
    whatsapp_settings = current_settings.get("whatsapp", {})
    return {**DEFAULT_WHATSAPP_SETTINGS, **whatsapp_settings}


@router.put("/settings")
async def update_whatsapp_settings(
    body: WhatsAppSettingsUpdate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """Update WhatsApp notification settings.

    Performs a Python-side merge of the provided fields into the existing
    ``settings.whatsapp`` JSONB object.
    """
    if body.trigger_moment is not None and body.trigger_moment not in VALID_TRIGGER_MOMENTS:
        raise HTTPException(
            status_code=422,
            detail=f"trigger_moment deve ser um de: {', '.join(sorted(VALID_TRIGGER_MOMENTS))}",
        )

    supabase = get_supabase_client()

    # Fetch current settings
    result = (
        supabase.table("psychologists")
        .select("settings")
        .eq("id", psychologist_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Psicologo nao encontrado")

    current_settings = result.data[0].get("settings", {}) or {}
    current_whatsapp = dict(current_settings.get("whatsapp", {}))

    # Merge provided fields (only non-None values)
    update_data = body.model_dump(exclude_none=True)
    current_whatsapp.update(update_data)
    current_settings["whatsapp"] = current_whatsapp

    # Update full settings object
    supabase.table("psychologists").update({
        "settings": current_settings,
    }).eq("id", psychologist_id).execute()

    return {"ok": True, **DEFAULT_WHATSAPP_SETTINGS, **current_whatsapp}


# ---------------------------------------------------------------------------
# Webhook handler (Evolution API callback)
# ---------------------------------------------------------------------------

WEBHOOK_STATUS_MAP = {
    "READ": "read",
    "DELIVERY_ACK": "delivered",
    "SENT": "sent",
}


@router.post("/webhook")
async def whatsapp_webhook(
    payload: dict,
    request: Request,
    x_evolution_signature: Optional[str] = Header(None, alias="x-evolution-signature"),
):
    """Receive webhook callbacks from Evolution API.

    Always returns 200 OK first. Verifies HMAC-SHA256 signature before processing.
    Handles:
    - ``messages.upsert`` — inbound messages from patients
    - ``messages.update`` — delivery/read status updates
    """
    raw_body = await request.body()
    if not _verify_webhook_signature(raw_body, x_evolution_signature):
        logger.warning("Invalid webhook signature from %s", request.client)
        return {"ok": True}  # Return 200 to avoid revealing the endpoint
    logger.info("WhatsApp webhook received", extra={
        "event": payload.get("event"),
        "instance": payload.get("instance"),
    })

    event = payload.get("event", "")
    instance = payload.get("instance", "")
    data = payload.get("data", {})

    if not event or not instance:
        return {"ok": True}

    try:
        if event == "messages.upsert":
            _process_webhook_upsert(data, instance)
        elif event == "messages.update":
            _process_webhook_update(data)
    except Exception as exc:
        logger.exception("Error processing webhook event=%s: %s", event, exc)

    return {"ok": True}


def _process_webhook_upsert(data: dict, instance: str) -> None:
    """Process an incoming (inbound) message from the webhook."""
    key = data.get("key", {}) if isinstance(data.get("key"), dict) else {}
    message = data.get("message", {}) if isinstance(data.get("message"), dict) else {}
    remote_jid = key.get("remoteJid", "")
    from_me = key.get("fromMe", False)
    message_id = key.get("id", "")

    message_text = (
        message.get("conversation", "")
        or (message.get("extendedTextMessage") or {}).get("text", "")
    )

    if from_me or not message_text:
        return

    phone = remote_jid.split("@")[0] if "@" in remote_jid else remote_jid

    # Extract psychologist_id from instance name (convention: tenant_<uid>)
    if not instance.startswith("tenant_"):
        logger.warning("Webhook instance name does not start with tenant_: %s", instance)
        return
    psychologist_id = instance[len("tenant_"):]

    supabase = get_supabase_client()

    # Find patient by phone number
    patient_result = (
        supabase.table("patients")
        .select("id, name")
        .eq("phone", phone)
        .execute()
    )
    if not patient_result.data:
        logger.warning("Patient not found for phone=%s on instance=%s — creating notification", phone, instance)
        supabase.table("clinic_notifications").insert({
            "tenant_id": psychologist_id,
            "title": "Mensagem recebida de numero desconhecido",
            "message": f"Telefone: {phone}. Texto: {message_text[:200]}",
            "type": "whatsapp_unknown_sender",
            "data": {"phone": phone, "whatsapp_message_id": message_id, "status": "unread"},
            "read": False,
            "created_at": "now()",
            "updated_at": "now()",
        }).execute()
        return

    patient_id = patient_result.data[0]["id"] if patient_result.data else None

    # Store raw body — Vue {{ }} handles output encoding for XSS protection
    # Store inbound message in chat_messages
    supabase.table("chat_messages").insert({
        "psychologist_id": psychologist_id,
        "patient_id": patient_id,
        "direction": "inbound",
        "body": message_text,
        "status": "received",
        "whatsapp_message_id": message_id,
        "created_at": "now()",
    }).execute()


def _process_webhook_update(data: dict) -> None:
    """Process a delivery/read status update from the webhook."""
    key = data.get("key", {}) if isinstance(data.get("key"), dict) else {}
    update = data.get("update", {}) if isinstance(data.get("update"), dict) else {}
    provider_message_id = key.get("id", "")
    status_raw = update.get("status", "")

    new_status = WEBHOOK_STATUS_MAP.get(status_raw)
    if not provider_message_id or not new_status:
        return

    supabase = get_supabase_client()

    # Update whatsapp_outbox
    supabase.table("whatsapp_outbox").update({
        "status": new_status,
    }).eq("provider_message_id", provider_message_id).execute()

    # Also update chat_messages
    supabase.table("chat_messages").update({
        "status": new_status,
    }).eq("whatsapp_message_id", provider_message_id).execute()


# ---------------------------------------------------------------------------
# Chat API
# ---------------------------------------------------------------------------


@router.get("/chat/{patient_id}")
async def get_chat_history(
    patient_id: str,
    limit: int = 50,
    before: Optional[str] = None,
    before_id: Optional[str] = None,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """Get chat message history for a patient.

    Query parameters:
    - ``limit``: Max messages (default 50, max 100)
    - ``before``: ISO timestamp cursor for pagination
    - ``before_id``: Message UUID cursor for tie-breaking (use with before)
    """
    supabase = get_supabase_client()

    # Verify patient belongs to this psychologist
    patient_check = (
        supabase.table("patients")
        .select("id")
        .eq("id", patient_id)
        .eq("psychologist_id", psychologist_id)
        .execute()
    )
    if not patient_check.data:
        raise HTTPException(status_code=404, detail="Paciente nao encontrado")

    limit = min(limit, 100)
    query = (
        supabase.table("chat_messages")
        .select("*")
        .eq("psychologist_id", psychologist_id)
        .eq("patient_id", patient_id)
        .order("created_at", desc=True)
        .limit(limit)
    )
    if before:
        query = query.lt("created_at", before)
    if before_id:
        query = query.lt("id", before_id)

    result = query.execute()

    # Return in ascending order (oldest first for UI convenience)
    messages = list(reversed(result.data)) if result.data else []
    return messages


@router.post("/chat/send")
async def send_chat_message(
    body: ChatSendRequest,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """Send a chat message to a patient via WhatsApp.

    Validates patient existence, phone number, and notification toggle
    before dispatching via WhatsAppService.
    """
    if not body.body.strip():
        raise HTTPException(status_code=422, detail="Mensagem nao pode estar vazia")
    if not body.patient_id.strip():
        raise HTTPException(status_code=422, detail="patient_id invalido")

    supabase = get_supabase_client()

    # Fetch patient with ownership verification
    patient_result = (
        supabase.table("patients")
        .select("id, phone, name, whatsapp_notifications_enabled")
        .eq("id", body.patient_id)
        .eq("psychologist_id", psychologist_id)
        .execute()
    )
    if not patient_result.data:
        raise HTTPException(status_code=404, detail="Paciente nao encontrado")

    patient = patient_result.data[0]

    if not patient.get("whatsapp_notifications_enabled", True):
        raise HTTPException(
            status_code=422,
            detail="Paciente com notificacoes WhatsApp desabilitadas.",
        )

    phone = patient.get("phone", "")
    if not phone:
        raise HTTPException(
            status_code=422,
            detail="Paciente sem numero de telefone cadastrado.",
        )

    # Normalize phone number
    try:
        normalized_phone = whatsapp_service.normalize_phone_to_e164_like(phone)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    instance_name = f"tenant_{psychologist_id}"

    # WhatsApp API accepts plain text — no HTML escaping needed
    send_result = await whatsapp_service.send_message(
        instance_name, normalized_phone, body.body.strip(),
    )

    if "error" not in send_result:
        # Extract provider_message_id from the send result
        key = send_result.get("key") if isinstance(send_result.get("key"), dict) else None
        provider_message_id = key.get("id") if key else None

        insert_result = (
            supabase.table("chat_messages")
            .insert({
                "psychologist_id": psychologist_id,
                "patient_id": body.patient_id,
                "direction": "outbound",
                "body": body.body.strip(),
                "status": "sent",
                "whatsapp_message_id": provider_message_id,
                "created_at": "now()",
            })
            .execute()
        )

        inserted_id = insert_result.data[0]["id"] if insert_result.data else None
        return {"ok": True, "message_id": inserted_id, "status": "sent"}

    # Humanize provider error
    status_code, detail = humanize_whatsapp_error(send_result, operation="send_message")
    raise HTTPException(status_code=status_code, detail=detail)


@router.get("/chat/unread")
async def get_unread_count(
    psychologist_id: str = Depends(get_psychologist_id),
):
    """Count unread inbound messages for the current psychologist."""
    supabase = get_supabase_client()
    result = (
        supabase.table("chat_messages")
        .select("*", count="exact")
        .eq("psychologist_id", psychologist_id)
        .eq("direction", "inbound")
        .eq("status", "received")
        .execute()
    )
    count = result.count if hasattr(result, "count") and result.count is not None else len(result.data)
    return {"count": count}
