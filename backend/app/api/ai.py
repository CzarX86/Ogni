"""AI utility endpoints.

Handlers used by the frontend to surface AI-driven capabilities such as
bio generation, daily operational briefs and tenant AI status. This module
delegates the heavy-lifting to dedicated services (bio generator, usage
tracker, model router) and focuses on input validation, ownership checks
and error translation for AI execution failures.
"""

from fastapi import APIRouter, Depends, Body, HTTPException
from typing import Dict
from app.services.auth import get_psychologist_id
from app.services.firebase import firebase_service
from app.services.bio_generator import get_bio_generator_service
from app.services.orb_branding import load_orb_branding_config
from app.services.model_router import resolve_model_for_task, get_tenant_settings
from app.services.usage_tracker import usage_tracker
from app.services.ai_execution import AIExecutionDeadlineError, AIExecutionAttemptsExhaustedError
from app.models.schemas import Appointment, AppointmentStatus, AIUsageLog
from datetime import datetime, timedelta

router = APIRouter(prefix="/ai", tags=["ai"])

@router.get("/status")
async def get_ai_status(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Returns AI status for the authenticated tenant.
    """
    doc = firebase_service.db.collection("ai_status").document(psychologist_id).get()
    if not doc.exists:
        return {
            "tenant_id": psychologist_id,
            "is_busy": False,
            "active_agent": None,
            "last_updated": None
        }
    data = doc.to_dict()
    data["tenant_id"] = psychologist_id
    return data

@router.post("/generate-bio")
async def generate_bio(
    details: Dict = Body(...),
    psychologist_id: str = Depends(get_psychologist_id)
):
    """
    Generates a professional bio for the psychologist.
    """
    settings = get_tenant_settings(psychologist_id)
    model_id = resolve_model_for_task(
        psychologist_id,
        task="bio",
        settings=settings,
        prompt_id="bio.instructions",
    )
    service = get_bio_generator_service(psychologist_id, model_id=model_id)
    try:
        generated_bio, usage = await service.generate_bio(details)
    except AIExecutionDeadlineError:
        raise HTTPException(
            status_code=504,
            detail="Nao foi possivel gerar a bio dentro do prazo configurado. Tente novamente.",
        )
    except AIExecutionAttemptsExhaustedError:
        raise HTTPException(
            status_code=502,
            detail="Nao foi possivel gerar a bio apos o limite de tentativas. Tente novamente.",
        )
    return {
        "bio": generated_bio,
        "usage": usage
    }


@router.get("/daily-ops-brief")
async def get_daily_ops_brief(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Returns an operational AI-oriented summary for today's clinic workflow.
    """
    now = datetime.utcnow()
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_day = now.replace(hour=23, minute=59, second=59, microsecond=999999)

    today_filters = [
        ("psychologist_id", "==", psychologist_id),
        ("start_time", ">=", start_of_day),
        ("start_time", "<=", end_of_day),
    ]
    appointments_today = firebase_service.list("appointments", Appointment, filters=today_filters)

    status_counts = {
        "confirmed": 0,
        "pending_confirmation": 0,
        "canceled": 0,
        "noshow": 0,
        "paid": 0,
        "completed": 0,
    }
    for app in appointments_today:
        status = (app.status or "").strip().lower()
        if status in status_counts:
            status_counts[status] += 1

    pending_patients = [
        app.patient_name or app.patient_id
        for app in appointments_today
        if (app.status or "").strip().lower() == AppointmentStatus.PENDING_CONFIRMATION
    ]

    overdue_start = now - timedelta(days=30)
    overdue_filters = [
        ("psychologist_id", "==", psychologist_id),
        ("start_time", ">=", overdue_start),
        ("start_time", "<", now),
    ]
    recent_appointments = firebase_service.list("appointments", Appointment, filters=overdue_filters)
    overdue_unpaid = [
        app for app in recent_appointments
        if (app.status or "").strip().lower() not in {
            AppointmentStatus.CANCELED,
            AppointmentStatus.NOSHOW,
            AppointmentStatus.PAID,
        }
    ]

    upcoming = sorted(
        [app for app in appointments_today if app.start_time >= now],
        key=lambda item: item.start_time
    )
    next_appointment = upcoming[0] if upcoming else None

    usage_filters = [
        ("tenant_id", "==", psychologist_id),
        ("timestamp", ">=", start_of_day),
        ("timestamp", "<=", end_of_day),
    ]
    usage_logs = firebase_service.list("ai_usage_logs", AIUsageLog, filters=usage_filters)
    total_tokens_today = sum(log.total_tokens for log in usage_logs)
    pricing_rules = usage_tracker.list_pricing_rules()
    total_cost_usd_today = 0.0
    for log in usage_logs:
        cost_usd, _ = usage_tracker.estimate_cost(
            model=log.model,
            input_tokens=log.input_tokens,
            output_tokens=log.output_tokens,
            at=log.timestamp,
            pricing_rules=pricing_rules,
        )
        total_cost_usd_today += cost_usd
    total_cost_usd_today = round(total_cost_usd_today, 6)

    lines = [
        f"Resumo operacional de {start_of_day.strftime('%d/%m/%Y')}",
        f"- Consultas hoje: {len(appointments_today)}",
        f"- Pendentes de confirmação: {status_counts['pending_confirmation']}",
        f"- Não pagas (últimos 30 dias): {len(overdue_unpaid)}",
        f"- Uso de IA hoje: {total_tokens_today} tokens (USD {total_cost_usd_today:.4f})",
    ]
    if next_appointment:
        lines.append(
            f"- Próxima consulta: {next_appointment.start_time.strftime('%H:%M')} com {next_appointment.patient_name or next_appointment.patient_id}"
        )
    if pending_patients:
        lines.append("- Pacientes pendentes: " + ", ".join(pending_patients[:8]))

    return {
        "date": start_of_day.date().isoformat(),
        "counts": {
            "appointments_today": len(appointments_today),
            **status_counts,
            "overdue_unpaid_last_30_days": len(overdue_unpaid),
        },
        "next_appointment": {
            "id": next_appointment.id,
            "patient_name": next_appointment.patient_name,
            "start_time": next_appointment.start_time,
            "status": next_appointment.status,
        } if next_appointment else None,
        "pending_patients": pending_patients,
        "ai_usage_today": {
            "interactions": len(usage_logs),
            "tokens": total_tokens_today,
            "estimated_cost_usd": total_cost_usd_today,
        },
        "brief_markdown": "\n".join(lines),
    }


@router.get("/orb-config")
async def get_public_orb_config():
    """
    Public endpoint used by landing pages to render the official Orb branding.
    """
    return load_orb_branding_config()
