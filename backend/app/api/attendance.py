import logging
import os
from fastapi import APIRouter, HTTPException, Depends
from app.services.supabase import get_supabase_client
from app.services.auth import get_psychologist_id
from app.services.billing import calculate_charge_for_appointment
from app.services.placeholder_engine import substitute_placeholders, build_message_context
from datetime import datetime, timezone
from pydantic import BaseModel

logger = logging.getLogger("psicosecretary")

router = APIRouter(prefix="/appointments", tags=["attendance"])

ALLOWED_TRANSITIONS = {
    "agendado": ["confirmado", "cancelado"],
    "confirmado": ["em_andamento", "cancelado"],
    "em_andamento": ["concluido", "cancelado"],
    "concluido": [],
    "cancelado": [],
}



async def update_appointment_status_internal(
    supabase,
    appointment_id: str,
    new_status: str,
    psychologist_id: str,
) -> dict:
    result = (
        supabase.table("appointments")
        .select("*")
        .eq("id", appointment_id)
        .eq("psychologist_id", psychologist_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Consulta não encontrada")

    appointment = result.data[0]
    current_status = appointment["status"]

    allowed = ALLOWED_TRANSITIONS.get(current_status, [])
    if new_status not in allowed:
        raise HTTPException(
            status_code=422,
            detail=f"Transição inválida: {current_status} -> {new_status}",
        )

    update_result = supabase.table("appointments").update({
        "status": new_status,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }).eq("id", appointment_id).eq("psychologist_id", psychologist_id).execute()

    if not update_result.data:
        logger.error(f"Appointment {appointment_id} not found during status update")
        raise HTTPException(status_code=404, detail="Consulta nao encontrada durante atualizacao de status")

    # WhatsApp confirmation trigger — respect trigger_moment setting
    if new_status == "confirmado" and appointment.get("patient_id"):
        try:
            psy_settings = supabase.table("psychologists").select("settings").eq("id", psychologist_id).execute()
            if psy_settings.data:
                settings = psy_settings.data[0].get("settings", {}) or {}
                whatsapp_cfg = settings.get("whatsapp", {}) if isinstance(settings.get("whatsapp"), dict) else {}
                trigger_moment = whatsapp_cfg.get("trigger_moment", "ambos")
                if trigger_moment in ("confirmacao", "ambos"):
                    await maybe_enqueue_confirmation(supabase, psychologist_id, appointment)
        except Exception as e:
            logger.error(f"Falha ao enfileirar confirmacao WhatsApp: {e}")

    billing_info = None
    if new_status == "concluido" and appointment.get("patient_id"):
        billing_info = await calculate_charge_for_appointment(
            psychologist_id, appointment["patient_id"], appointment_id
        )

    response = {
        "status": "ok",
        "new_status": new_status,
    }
    if billing_info:
        response["billing_info"] = billing_info

    return response


async def maybe_enqueue_confirmation(supabase, psychologist_id: str, appointment: dict) -> None:
    """
    Enfileira mensagem de confirmacao WhatsApp se toggles permitirem.
    Chamado apos update_appointment_status_internal() quando status -> confirmado.
    Falhas silenciosas (log apenas) — nao quebram o fluxo de status.
    """
    # 1. Global toggle: buscar psychologists.settings.whatsapp.confirmations_enabled
    psy = supabase.table("psychologists").select("settings, name").eq("id", psychologist_id).execute()
    if not psy.data:
        return
    psychologist_data = psy.data[0]
    settings = psychologist_data.get("settings", {}) if isinstance(psychologist_data.get("settings"), dict) else {}
    whatsapp_settings = settings.get("whatsapp", {}) if isinstance(settings.get("whatsapp"), dict) else {}

    confirmations_enabled = whatsapp_settings.get("confirmations_enabled", True)
    if not confirmations_enabled:
        logger.info(f"Confirmacoes WhatsApp desabilitadas para psicologa {psychologist_id}")
        return

    # 2. Patient toggle
    patient_id = appointment.get("patient_id")
    if not patient_id:
        return
    patient = supabase.table("patients").select("id, phone, name, whatsapp_notifications_enabled").eq("id", patient_id).execute()
    if not patient.data:
        return
    patient_data = patient.data[0]
    if not patient_data.get("whatsapp_notifications_enabled", True):
        logger.info(f"Notificacoes WhatsApp desabilitadas para paciente {patient_id}")
        return
    phone = patient_data.get("phone")
    if not phone:
        logger.info(f"Paciente {patient_id} sem telefone cadastrado")
        return

    # 3. Get template for event_type "confirmacao"
    template = supabase.table("message_templates").select("body").eq("psychologist_id", psychologist_id).eq("event_type", "confirmacao").eq("is_active", True).execute()
    if not template.data:
        logger.info(f"Template de confirmacao nao encontrado para psicologa {psychologist_id}")
        return
    template_body = template.data[0]["body"]

    # 4. Substitute placeholders
    context = build_message_context(
        appointment,
        patient_data,
        {"name": psychologist_data.get("name", "")}
    )
    body = substitute_placeholders(template_body, context)

    # 5. Enqueue in whatsapp_outbox
    idempotency_key = f"confirmacao_{appointment['id']}_{psychologist_id}"
    instance_name = f"tenant_{psychologist_id}"
    supabase.table("whatsapp_outbox").upsert({
        "idempotency_key": idempotency_key,
        "psychologist_id": psychologist_id,
        "patient_id": patient_id,
        "instance_name": instance_name,
        "number": phone,
        "body": body,
        "status": "pending",
        "context_type": "confirmacao",
        "context_id": appointment["id"],
        "attempts": 0,
        "max_attempts": 5,
        "next_retry_at": datetime.now(timezone.utc).isoformat(),
        "metadata": {},
    }, on_conflict="idempotency_key").execute()
    logger.info(f"Confirmacao WhatsApp enfileirada: appointment={appointment['id']}, paciente={patient_id}")
