from fastapi import APIRouter, HTTPException, Depends, Request
from app.services.firebase import firebase_service
from app.services.auth import get_psychologist_id, get_current_user
from app.services.whatsapp_errors import humanize_whatsapp_error
from app.services.whatsapp_dispatcher import whatsapp_dispatcher
from app.services.rate_limiter import enforce_rate_limit, RateLimitExceeded
from app.services.avatar_resolver import build_patient_avatar_fields
from app.models.schemas import Invitation, InvitationStatus, Patient, Psychologist, InvitationCreate, InvitationRegister
from datetime import datetime, timedelta
import os

router = APIRouter(prefix="/invitations", tags=["invitations"])

def _status_value(status) -> str:
    return status.value if isinstance(status, InvitationStatus) else status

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
        expires_at=datetime.utcnow() + timedelta(hours=expires_in_hours),
        status=InvitationStatus.PENDING
    )
    
    firebase_service.create("invitations", invitation, user_id=psychologist_id)
    return invitation

@router.get("/{token}")
async def get_invitation_details(token: str):
    """
    Publicly accessible endpoint to check invitation validity and get metadata.
    """
    filters = [("token", "==", token)]
    invitations = firebase_service.list("invitations", Invitation, filters=filters, limit=1)
    
    if not invitations:
        raise HTTPException(status_code=404, detail="Convite não encontrado")
    
    invitation = invitations[0]
    status_value = _status_value(invitation.status)
    
    if status_value != InvitationStatus.PENDING.value or invitation.expires_at < datetime.utcnow():
        if status_value == InvitationStatus.PENDING.value and invitation.expires_at < datetime.utcnow():
            firebase_service.update(
                "invitations",
                invitation.id,
                {"status": InvitationStatus.EXPIRED.value},
                user_id=invitation.psychologist_id
            )
        raise HTTPException(status_code=400, detail="Este convite expirou ou já foi utilizado")
    
    # Get psychologist info to show in the registration page
    psychologist = firebase_service.get("psychologists", invitation.psychologist_id, Psychologist)
    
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

@router.post("/{token}/register")
async def register_patient(token: str, patient_data: InvitationRegister):
    """
    Public endpoint for a patient to register using an invitation token.
    Updates existing patient record if patient_id is present in the invitation.
    """
    filters = [("token", "==", token)]
    invitations = firebase_service.list("invitations", Invitation, filters=filters, limit=1)
    
    if not invitations:
        raise HTTPException(status_code=404, detail="Convite não encontrado")
    
    invitation = invitations[0]
    status_value = _status_value(invitation.status)
    
    if status_value != InvitationStatus.PENDING.value or invitation.expires_at < datetime.utcnow():
        if status_value == InvitationStatus.PENDING.value and invitation.expires_at < datetime.utcnow():
            firebase_service.update(
                "invitations",
                invitation.id,
                {"status": InvitationStatus.EXPIRED.value},
                user_id=invitation.psychologist_id
            )
        raise HTTPException(status_code=400, detail="Convite inválido ou expirado")
    
    payload = patient_data.model_dump(exclude_none=True)
    consent_version = patient_data.lgpd_consent_version or "v1"
    payload["lgpd_consent"] = True
    payload["lgpd_consent_at"] = datetime.utcnow()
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
        {"status": InvitationStatus.ACCEPTED.value, "accepted_at": datetime.utcnow()},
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

    filters = [("token", "==", token)]
    invitations = firebase_service.list("invitations", Invitation, filters=filters, limit=1)
    if not invitations:
        raise HTTPException(status_code=404, detail="Convite não encontrado")

    invitation = invitations[0]
    status_value = _status_value(invitation.status)
    if invitation.psychologist_id != user["uid"]:
        raise HTTPException(status_code=403, detail="Acesso negado para este convite")

    if status_value != InvitationStatus.PENDING.value or invitation.expires_at < datetime.utcnow():
        if status_value == InvitationStatus.PENDING.value and invitation.expires_at < datetime.utcnow():
            firebase_service.update(
                "invitations",
                invitation.id,
                {"status": InvitationStatus.EXPIRED.value},
                user_id=invitation.psychologist_id
            )
        raise HTTPException(status_code=400, detail="Convite inválido ou expirado")
    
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

    if not result.get("ok") and result.get("status") != "retry_scheduled":
        status_code, detail = humanize_whatsapp_error(result.get("result") or result, operation="send_message")
        raise HTTPException(status_code=status_code, detail=detail)

    return {
        "message": "Convite enviado com sucesso via WhatsApp" if result.get("ok") else "Convite enfileirado para reenvio automático.",
        "dispatch_status": result.get("status"),
        "dispatch_message_id": result.get("message_id"),
    }
