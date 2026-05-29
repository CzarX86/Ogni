from typing import Optional
from app.services.supabase import get_supabase_client
from app.services.whatsapp_service import whatsapp_service
from app.models.schemas import Invitation, Patient
from datetime import datetime, timedelta
import uuid
import os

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
            supabase = get_supabase_client()

            # 1. Create minimal patient
            patient = Patient(
                psychologist_id=self.tenant_id,
                name=name,
                phone=phone
            )
            patient_result = supabase.table("patients").insert(patient.model_dump()).execute()
            if not patient_result.data:
                return "Error creating patient."
            patient_id = patient_result.data[0]["id"]

            # 2. Create invitation
            token = str(uuid.uuid4())
            invitation = Invitation(
                psychologist_id=self.tenant_id,
                patient_id=patient_id,
                patient_name=name,
                token=token,
                expires_at=datetime.utcnow() + timedelta(hours=48)
            )
            supabase.table("invitations").insert(invitation.model_dump()).execute()

            # 3. Send WhatsApp
            # In production this should come from an environment variable or config
            public_app_url = os.getenv("PUBLIC_APP_URL", "https://psicosecretary.web.app")
            link = f"{public_app_url.rstrip('/')}/register/{token}"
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
