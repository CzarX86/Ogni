from typing import Optional
from app.services.firebase import firebase_service
from app.services.whatsapp_service import whatsapp_service
from app.models.schemas import Invitation, Patient
from datetime import datetime, timedelta
import uuid

class InvitationTools:
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id

    async def send_registration_invitation(self, name: str, phone: str) -> str:
        """
        Creates a minimal patient record and sends a secure registration link via WhatsApp.
        Use this when a therapist wants to register a new patient but wants the patient to fill their own details.
        
        Args:
            name (str): The patient's full name.
            phone (str): The patient's WhatsApp number.
        """
        try:
            # 1. Create minimal patient
            patient = Patient(
                psychologist_id=self.tenant_id,
                name=name,
                phone=phone
            )
            patient_id = firebase_service.create("patients", patient)
            
            # 2. Create invitation
            token = str(uuid.uuid4())
            invitation = Invitation(
                psychologist_id=self.tenant_id,
                patient_id=patient_id,
                patient_name=name,
                token=token,
                expires_at=datetime.utcnow() + timedelta(hours=48)
            )
            firebase_service.create("invitations", invitation)
            
            # 3. Send WhatsApp
            # In production this should come from an environment variable or config
            link = f"https://psicosecretary.web.app/register/{token}"
            message = (
                f"Olá {name}! 👋\n\n"
                f"Para agilizarmos seu atendimento na clínica, por favor preencha seus dados cadastrais através deste link seguro: {link}\n\n"
                f"Este link é válido por 48 horas. Se tiver dúvidas, estou à disposição!"
            )
            
            instance_name = f"tenant_{self.tenant_id}"
            await whatsapp_service.send_message(instance_name, phone, message)
            
            return f"Patient '{name}' created with ID {patient_id}. Invitation sent via WhatsApp to {phone}."
        except Exception as e:
            return f"Error sending invitation: {str(e)}"
