"""Clinical AI endpoints.

Lightweight handlers to trigger or retrieve pre-consultation AI reports.
These endpoints validate ownership of the appointment and patient and
delegate heavy processing to the ``PreConsultationPipeline`` and the
daily scheduler service.
"""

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
    """Manually trigger the daily pre-consultation batch for a tenant.

    This endpoint invokes the daily scheduler for the authenticated
    psychologist. It is intended for manual reprocessing and smoke tests.

    Args:
        force: When True, forces reprocessing even if a cached report exists.
        psychologist_id: Injected tenant id via dependency.

    Returns:
        The scheduler task result (whatever the scheduler returns).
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
    """Generate or retrieve a pre-consultation report for an appointment.

    Validates that the appointment and patient belong to the requesting
    psychologist before delegating to ``PreConsultationPipeline``.

    Args:
        appointment_id: Firestore id of the appointment.
        force: When True, regenerate the report instead of returning cached.
        psychologist_id: Injected tenant id via dependency.

    Returns:
        The pipeline-generated report object (format defined by pipeline).

    Raises:
        HTTPException: 404 when the appointment or patient cannot be found
            or are not owned by the authenticated psychologist.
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
