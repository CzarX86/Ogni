from fastapi import APIRouter, HTTPException, Depends, Request
from app.services.firebase import firebase_service
from app.services.auth import get_psychologist_id, get_current_user
from app.services.whatsapp_errors import humanize_whatsapp_error
from app.services.whatsapp_dispatcher import whatsapp_dispatcher
from app.services.rate_limiter import enforce_rate_limit, RateLimitExceeded
from app.services.avatar_resolver import build_patient_avatar_fields
from app.services.webpush_service import webpush_service
from app.models.schemas import Invitation, InvitationStatus, Patient, Psychologist, InvitationCreate, InvitationRegister
from datetime import datetime, timedelta, timezone
from typing import Any, Dict
import hashlib
import os

router = APIRouter(prefix="/invitations", tags=["invitations"])

def _status_value(status) -> str:
    return status.value if isinstance(status, InvitationStatus) else status


def _utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _to_naive_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def _is_invitation_expired(invitation: Invitation, now: datetime | None = None) -> bool:
    current = now or _utc_now_naive()
    return _to_naive_utc(invitation.expires_at) < current


def _get_invitation_by_token(token: str) -> Invitation:
    filters = [("token", "==", token)]
    invitations = firebase_service.list("invitations", Invitation, filters=filters, limit=1)
    if not invitations:
        raise HTTPException(status_code=404, detail="Convite não encontrado")
    return invitations[0]


def _assert_invitation_is_pending(invitation: Invitation, error_message: str) -> None:
    status_value = _status_value(invitation.status)
    is_expired = _is_invitation_expired(invitation)
    if status_value != InvitationStatus.PENDING.value or is_expired:
        if status_value == InvitationStatus.PENDING.value and is_expired:
            firebase_service.update(
                "invitations",
                invitation.id,
                {"status": InvitationStatus.EXPIRED.value},
                user_id=invitation.psychologist_id
            )
        raise HTTPException(status_code=400, detail=error_message)


def _extract_webpush_subscription(payload: Dict[str, Any]) -> Dict[str, Any]:
    raw = payload.get("subscription")
    subscription = raw if isinstance(raw, dict) else payload
    endpoint = str(subscription.get("endpoint") or "").strip()
    keys = subscription.get("keys")
    p256dh = str((keys or {}).get("p256dh") or "").strip() if isinstance(keys, dict) else ""
    auth = str((keys or {}).get("auth") or "").strip() if isinstance(keys, dict) else ""
    if not endpoint or not p256dh or not auth:
        raise HTTPException(status_code=400, detail="Assinatura push inválida.")
    return {
        "endpoint": endpoint,
        "keys": {"p256dh": p256dh, "auth": auth},
    }


def _upsert_push_subscription_for_invitation(invitation: Invitation, subscription: Dict[str, Any]) -> str:
    endpoint = str(subscription.get("endpoint") or "").strip()
    digest = hashlib.sha256(f"{invitation.token}|{endpoint}".encode("utf-8")).hexdigest()
    doc_id = f"sub_{digest[:40]}"
    now = _utc_now_naive()
    firebase_service.db.collection("notification_subscriptions").document(doc_id).set(
        {
            "id": doc_id,
            "type": "webpush",
            "invitation_id": invitation.id,
            "invitation_token": invitation.token,
            "psychologist_id": invitation.psychologist_id,
            "endpoint": endpoint,
            "subscription": subscription,
            "active": True,
            "created_at": now,
            "updated_at": now,
            "last_seen_at": now,
        },
        merge=True,
    )
    return doc_id


async def _send_invitation_push_fallback(invitation: Invitation, *, link: str, patient_name: str) -> Dict[str, int]:
    if not webpush_service.is_enabled():
        return {"attempted": 0, "sent": 0, "failed": 0}

    docs = (
        firebase_service.db.collection("notification_subscriptions")
        .where("invitation_token", "==", invitation.token)
        .limit(50)
        .stream()
    )
    attempted = 0
    sent = 0
    failed = 0
    now = _utc_now_naive()

    for doc in docs:
        data = doc.to_dict() or {}
        if data.get("active") is False:
            continue
        subscription = data.get("subscription")
        if not isinstance(subscription, dict):
            continue
        attempted += 1
        result = webpush_service.send_notification(
            subscription_info=subscription,
            title="Convite de cadastro",
            body=f"Olá {patient_name}, abra o app para concluir seu cadastro.",
            data={"url": link, "type": "invitation_fallback", "token": invitation.token},
            ttl_seconds=1800,
        )
        if result.get("ok"):
            sent += 1
            firebase_service.db.collection("notification_subscriptions").document(doc.id).set(
                {"updated_at": now, "last_sent_at": now},
                merge=True,
            )
            continue

        failed += 1
        status_code = result.get("status_code")
        if status_code in (404, 410):
            firebase_service.db.collection("notification_subscriptions").document(doc.id).set(
                {
                    "active": False,
                    "deactivated_reason": "push_subscription_expired",
                    "deactivated_at": now,
                    "updated_at": now,
                },
                merge=True,
            )
    return {"attempted": attempted, "sent": sent, "failed": failed}

@router.post("/", response_model=Invitation)
async def create_invitation(payload: InvitationCreate, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Creates a new invitation link for a patient.
    Can be linked to an existing patient record via patient_id.
    """
    patient_name = payload.patient_name
    patient_id = payload.patient_id
    expires_in_hours = payload.expires_in_hours or 48
    try:
        expires_in_hours = int(expires_in_hours)
    except Exception:
        expires_in_hours = 48
    expires_in_hours = max(1, min(expires_in_hours, 168))
    
    # If patient_id is provided, ensure ownership and optionally fill the name
    if patient_id:
        patient = firebase_service.get("patients", patient_id, Patient)
        if not patient or patient.psychologist_id != psychologist_id:
            raise HTTPException(status_code=404, detail="Paciente não encontrado")
        if not patient_name:
            patient_name = patient.name
    
    invitation = Invitation(
        psychologist_id=psychologist_id,
        patient_id=patient_id,
        patient_name=patient_name,
        expires_at=_utc_now_naive() + timedelta(hours=expires_in_hours),
        status=InvitationStatus.PENDING
    )
    
    firebase_service.create("invitations", invitation, user_id=psychologist_id)
    return invitation

@router.get("/{token}")
async def get_invitation_details(token: str):
    """
    Publicly accessible endpoint to check invitation validity and get metadata.
    """
    invitation = _get_invitation_by_token(token)
    _assert_invitation_is_pending(invitation, "Este convite expirou ou já foi utilizado")
    
    # Get psychologist info to show in the registration page
    psychologist = firebase_service.get("psychologists", invitation.psychologist_id, Psychologist)
    status_value = _status_value(invitation.status)
    
    invitation_public = {
        "patient_name": invitation.patient_name,
        "expires_at": invitation.expires_at,
        "status": status_value
    }

    return {
        "invitation": invitation_public,
        "psychologist": {
            "name": psychologist.name,
            "crp": psychologist.crp,
            "bio": psychologist.bio,
            "avatar_url": psychologist.avatar_url
        } if psychologist else None
    }

@router.post("/{token}/pwa-subscribe")
async def subscribe_push_fallback(token: str, payload: dict):
    """
    Registers a Web Push subscription associated with an invitation token.
    Used for fallback delivery if WhatsApp is unavailable.
    """
    if not webpush_service.is_enabled():
        raise HTTPException(status_code=503, detail="Notificações do aplicativo indisponíveis no momento.")

    invitation = _get_invitation_by_token(token)
    _assert_invitation_is_pending(invitation, "Convite inválido ou expirado")
    subscription = _extract_webpush_subscription(payload or {})
    subscription_id = _upsert_push_subscription_for_invitation(invitation, subscription)
    return {"ok": True, "subscription_id": subscription_id}

@router.post("/{token}/register")
async def register_patient(token: str, patient_data: InvitationRegister):
    """
    Public endpoint for a patient to register using an invitation token.
    Updates existing patient record if patient_id is present in the invitation.
    """
    invitation = _get_invitation_by_token(token)
    _assert_invitation_is_pending(invitation, "Convite inválido ou expirado")
    
    payload = patient_data.model_dump(exclude_none=True)
    consent_version = patient_data.lgpd_consent_version or "v1"
    payload["lgpd_consent"] = True
    payload["lgpd_consent_at"] = _utc_now_naive()
    payload["lgpd_consent_version"] = consent_version
    payload["registration_source"] = "invitation"
    payload["invitation_id"] = invitation.id
    if invitation.patient_id:
        # Update existing patient
        existing = firebase_service.get("patients", invitation.patient_id, Patient)
        if not existing or existing.psychologist_id != invitation.psychologist_id:
            raise HTTPException(status_code=404, detail="Paciente não encontrado")
        avatar_fields = await build_patient_avatar_fields(
            payload=payload,
            psychologist_id=invitation.psychologist_id,
            existing=existing.model_dump(),
        )
        firebase_service.update(
            "patients",
            invitation.patient_id,
            {**payload, **avatar_fields},
            user_id=invitation.psychologist_id
        )
        patient_id = invitation.patient_id
    else:
        # Create new patient
        avatar_fields = await build_patient_avatar_fields(
            payload=payload,
            psychologist_id=invitation.psychologist_id,
        )
        patient = Patient(
            psychologist_id=invitation.psychologist_id,
            **payload,
            **avatar_fields,
        )
        patient_id = firebase_service.create("patients", patient, user_id=invitation.psychologist_id)
    
    # Mark invitation as accepted
    firebase_service.update(
        "invitations",
        invitation.id,
        {"status": InvitationStatus.ACCEPTED.value, "accepted_at": _utc_now_naive()},
        user_id=invitation.psychologist_id
    )
    
    return {"message": "Cadastro realizado com sucesso", "patient_id": patient_id}

@router.post("/send")
async def send_invitation_whatsapp(payload: dict, request: Request, user = Depends(get_current_user)):
    """
    Sends an invitation link via WhatsApp.
    """
    token = payload.get("token")
    phone = payload.get("phone")
    
    if not token or not phone:
        raise HTTPException(status_code=400, detail="Token e Telefone são obrigatórios")

    invitation = _get_invitation_by_token(token)
    if invitation.psychologist_id != user["uid"]:
        raise HTTPException(status_code=403, detail="Acesso negado para este convite")
    _assert_invitation_is_pending(invitation, "Convite inválido ou expirado")
    
    requester_ip = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else "unknown")
    try:
        enforce_rate_limit("invite_user", user.get("uid", "unknown"), int(os.getenv("WHATSAPP_INVITE_MAX_PER_HOUR", "60")), 3600)
        enforce_rate_limit("invite_ip", requester_ip, int(os.getenv("WHATSAPP_INVITE_MAX_PER_IP_PER_HOUR", "120")), 3600)
    except RateLimitExceeded as exc:
        raise HTTPException(status_code=429, detail=f"Limite de envio atingido. Tente novamente em {exc.retry_after_seconds}s.")

    # Construct the message
    public_app_url = os.getenv("PUBLIC_APP_URL", "https://psicosecretary.web.app")
    link = f"{public_app_url.rstrip('/')}/register/{token}"
    patient_name = payload.get("patient_name") or invitation.patient_name or "Paciente"
    message = (
        f"Olá {patient_name}! 👋\n\n"
        f"Para agilizarmos seu atendimento, por favor preencha seus dados cadastrais através deste link seguro: {link}\n\n"
        f"Este link é válido por 48 horas. Se tiver qualquer dúvida, estou à disposição!"
    )
    
    instance_name = f"tenant_{user['uid']}"
    result = await whatsapp_dispatcher.send_text_reliable(
        instance_name=instance_name,
        number=phone,
        text=message,
        idempotency_key=f"invite:{invitation.id}:{phone}",
        context_type="invitation",
        context_id=invitation.id,
        metadata={"psychologist_id": user.get("uid"), "token": token},
    )

    fallback_summary = {"attempted": 0, "sent": 0, "failed": 0}
    if not result.get("ok") or result.get("status") == "retry_scheduled":
        fallback_summary = await _send_invitation_push_fallback(
            invitation,
            link=link,
            patient_name=patient_name,
        )

    if not result.get("ok") and result.get("status") != "retry_scheduled":
        if fallback_summary.get("sent", 0) > 0:
            return {
                "message": "WhatsApp indisponível. Notificação enviada pelo aplicativo.",
                "dispatch_status": result.get("status"),
                "dispatch_message_id": result.get("message_id"),
                "fallback_channel": "pwa_push",
                "fallback_sent": fallback_summary.get("sent", 0),
            }
        status_code, detail = humanize_whatsapp_error(result.get("result") or result, operation="send_message")
        raise HTTPException(status_code=status_code, detail=detail)

    if result.get("status") == "retry_scheduled" and fallback_summary.get("sent", 0) > 0:
        return {
            "message": "Convite enfileirado no WhatsApp e notificação enviada pelo aplicativo.",
            "dispatch_status": result.get("status"),
            "dispatch_message_id": result.get("message_id"),
            "fallback_channel": "pwa_push",
            "fallback_sent": fallback_summary.get("sent", 0),
        }

    return {
        "message": "Convite enviado com sucesso via WhatsApp" if result.get("ok") else "Convite enfileirado para reenvio automático.",
        "dispatch_status": result.get("status"),
        "dispatch_message_id": result.get("message_id"),
        "fallback_channel": "pwa_push" if fallback_summary.get("sent", 0) > 0 else None,
        "fallback_sent": fallback_summary.get("sent", 0),
    }
