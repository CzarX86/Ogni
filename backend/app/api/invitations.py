from fastapi import APIRouter, HTTPException, Depends
from app.services.firebase import firebase_service
from app.services.auth import get_psychologist_id, get_current_user
from app.services.whatsapp_service import whatsapp_service
from app.models.schemas import Invitation, InvitationStatus, Patient, Psychologist
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import uuid

router = APIRouter(prefix="/invitations", tags=["invitations"])

@router.post("/", response_model=Invitation)
async def create_invitation(payload: Dict, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Creates a new invitation link for a patient.
    Can be linked to an existing patient record via patient_id.
    """
    patient_name = payload.get("patient_name")
    patient_id = payload.get("patient_id")
    expires_in_hours = payload.get("expires_in_hours", 48)
    
    # If patient_id is provided, try to get the name if not provided
    if patient_id and not patient_name:
        patient = firebase_service.get("patients", patient_id, Patient)
        if patient:
            patient_name = patient.name
    
    invitation = Invitation(
        psychologist_id=psychologist_id,
        patient_id=patient_id,
        patient_name=patient_name,
        expires_at=datetime.utcnow() + timedelta(hours=expires_in_hours),
        status=InvitationStatus.PENDING
    )
    
    firebase_service.create("invitations", invitation)
    return invitation

@router.get("/{token}")
async def get_invitation_details(token: str):
    """
    Publicly accessible endpoint to check invitation validity and get metadata.
    """
    filters = [("token", "==", token)]
    invitations = firebase_service.list("invitations", Invitation, filters=filters)
    
    if not invitations:
        raise HTTPException(status_code=404, detail="Convite não encontrado")
    
    invitation = invitations[0]
    
    if invitation.status != InvitationStatus.PENDING or invitation.expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Este convite expirou ou já foi utilizado")
    
    # Get psychologist info to show in the registration page
    psychologist = firebase_service.get("psychologists", invitation.psychologist_id, Psychologist)
    
    return {
        "invitation": invitation,
        "psychologist": {
            "name": psychologist.name,
            "crp": psychologist.crp,
            "bio": psychologist.bio
        } if psychologist else None
    }

@router.post("/{token}/register")
async def register_patient(token: str, patient_data: Dict):
    """
    Public endpoint for a patient to register using an invitation token.
    Updates existing patient record if patient_id is present in the invitation.
    """
    filters = [("token", "==", token)]
    invitations = firebase_service.list("invitations", Invitation, filters=filters)
    
    if not invitations:
        raise HTTPException(status_code=404, detail="Convite não encontrado")
    
    invitation = invitations[0]
    
    if invitation.status != InvitationStatus.PENDING or invitation.expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Convite inválido ou expirado")
    
    if invitation.patient_id:
        # Update existing patient
        firebase_service.update("patients", invitation.patient_id, patient_data)
        patient_id = invitation.patient_id
    else:
        # Create new patient
        patient = Patient(
            psychologist_id=invitation.psychologist_id,
            **patient_data
        )
        patient_id = firebase_service.create("patients", patient)
    
    # Mark invitation as accepted
    firebase_service.update("invitations", invitation.id, {"status": InvitationStatus.ACCEPTED})
    
    return {"message": "Cadastro realizado com sucesso", "patient_id": patient_id}

@router.post("/send")
async def send_invitation_whatsapp(payload: Dict, user = Depends(get_current_user)):
    """
    Sends an invitation link via WhatsApp.
    """
    token = payload.get("token")
    phone = payload.get("phone")
    patient_name = payload.get("patient_name", "Paciente")
    
    if not token or not phone:
        raise HTTPException(status_code=400, detail="Token e Telefone são obrigatórios")
    
    # Construct the message
    link = f"https://psicosecretary.web.app/register/{token}" # Better to use a config or dynamic base URL
    message = (
        f"Olá {patient_name}! 👋\n\n"
        f"Para agilizarmos seu atendimento, por favor preencha seus dados cadastrais através deste link seguro: {link}\n\n"
        f"Este link é válido por 48 horas. Se tiver qualquer dúvida, estou à disposição!"
    )
    
    instance_name = f"tenant_{user['uid']}"
    result = await whatsapp_service.send_message(instance_name, phone, message)
    
    if "error" in result:
        raise HTTPException(status_code=500, detail=f"Erro ao enviar WhatsApp: {result['error']}")
        
    return {"message": "Convite enviado com sucesso via WhatsApp"}
