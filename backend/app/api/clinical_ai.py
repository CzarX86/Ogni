from fastapi import APIRouter, Depends, HTTPException, Query

from app.models.schemas import Appointment, Patient
from app.services.auth import get_psychologist_id
from app.services.firebase import firebase_service
from app.services.pre_consultation_pipeline import (
    PreConsultationPipeline,
    get_daily_pre_consultation_scheduler,
)


router = APIRouter(prefix="/clinic/ai", tags=["clinical-ai"])


@router.post("/pre-report/daily-run")
async def run_daily_pre_report_generation(
    force: bool = Query(False),
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Manually triggers today's pre-consultation batch for the authenticated psychologist.
    Useful for production smoke tests and forced reprocessing.
    """
    scheduler = get_daily_pre_consultation_scheduler()
    return await scheduler.run_for_tenant_id(
        psychologist_id,
        force=force,
        trigger="manual_api",
        honor_schedule_window=False,
    )


@router.get("/pre-report/{appointment_id}")
async def generate_pre_consultation_report(
    appointment_id: str,
    force: bool = Query(False),
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Returns a pre-consultation report.
    - By default, serves cached report when available.
    - Use force=1 to regenerate on demand.
    """
    appointment = firebase_service.get("appointments", appointment_id, Appointment)
    if not appointment or appointment.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Consulta não encontrada.")

    patient = firebase_service.get("patients", appointment.patient_id, Patient)
    if not patient or patient.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Paciente não encontrado.")

    pipeline = PreConsultationPipeline(tenant_id=psychologist_id, user_id=psychologist_id)
    return await pipeline.ensure_report_for_appointment(
        appointment=appointment,
        patient=patient,
        force=force,
        trigger="on_demand",
    )
