from fastapi import APIRouter, HTTPException, Depends, Query
from app.services.supabase import get_supabase_client
from app.services.auth import get_psychologist_id
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone

router = APIRouter(prefix="/appointments", tags=["appointments"])


class AppointmentCreate(BaseModel):
    start_time: datetime
    end_time: datetime
    title: Optional[str] = None
    color: Optional[str] = None


class AppointmentSchedule(BaseModel):
    patient_id: str


class AppointmentStatusUpdate(BaseModel):
    status: str  # "confirmado", "realizado", "cancelado"


@router.get("")
@router.get("/")
async def list_appointments(
    start: str = Query(...),
    end: str = Query(...),
    status: Optional[str] = Query(None),
    psychologist_id: str = Depends(get_psychologist_id),
):
    supabase = get_supabase_client()
    query = (
        supabase.table("appointments")
        .select("*, patient:patients(*)")
        .eq("psychologist_id", psychologist_id)
        .gte("start_time", start)
        .lte("start_time", end)
        .order("start_time")
    )
    if status:
        query = query.eq("status", status)
    result = query.execute()
    return result.data


@router.post("")
@router.post("/")
async def create_appointment(
    appointment_in: AppointmentCreate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    data = {
        "psychologist_id": psychologist_id,
        "start_time": appointment_in.start_time.isoformat(),
        "end_time": appointment_in.end_time.isoformat(),
        "title": appointment_in.title,
        "color": appointment_in.color,
        "patient_id": None,
        "status": "agendado",
    }
    supabase = get_supabase_client()
    try:
        result = supabase.table("appointments").insert(data).execute()
    except Exception as e:
        err = str(e).lower()
        if "exclusion" in err or "conflicting" in err or "overlap" in err:
            raise HTTPException(status_code=409, detail="Horário conflitante com consulta existente")
        raise
    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to create appointment")
    return result.data[0]


@router.patch("/{appointment_id}/schedule")
async def schedule_patient(
    appointment_id: str,
    schedule_in: AppointmentSchedule,
    psychologist_id: str = Depends(get_psychologist_id),
):
    supabase = get_supabase_client()
    slot = (
        supabase.table("appointments")
        .select("*")
        .eq("id", appointment_id)
        .eq("psychologist_id", psychologist_id)
        .execute()
    )
    if not slot.data:
        raise HTTPException(status_code=404, detail="Slot não encontrado")
    if slot.data[0].get("patient_id") is not None:
        raise HTTPException(status_code=404, detail="Slot já está agendado")
    if slot.data[0].get("status") != "agendado":
        raise HTTPException(status_code=404, detail="Slot não está disponível para agendamento")

    result = (
        supabase.table("appointments")
        .update({"patient_id": schedule_in.patient_id, "updated_at": datetime.now(timezone.utc).isoformat()})
        .eq("id", appointment_id)
        .eq("psychologist_id", psychologist_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to schedule patient")
    return result.data[0]


@router.patch("/{appointment_id}/status")
async def update_appointment_status(
    appointment_id: str,
    status_in: AppointmentStatusUpdate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    from app.api.attendance import update_appointment_status_internal

    supabase = get_supabase_client()
    return await update_appointment_status_internal(
        supabase, appointment_id, status_in.status, psychologist_id
    )
