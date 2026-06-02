from fastapi import APIRouter, HTTPException, Depends, Query
from app.services.supabase import get_supabase_client
from app.services.auth import get_psychologist_id
from pydantic import BaseModel
from typing import Optional, Dict, List
from datetime import datetime, timezone, timedelta

router = APIRouter(prefix="/appointments", tags=["appointments"])


class AppointmentCreate(BaseModel):
    start_time: datetime
    end_time: datetime
    title: Optional[str] = None
    color: Optional[str] = None


class AppointmentSchedule(BaseModel):
    patient_id: str


class AppointmentStatusUpdate(BaseModel):
    status: str  # "confirmado", "em_andamento", "concluido", "cancelado"


class AppointmentUpdate(BaseModel):
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    patient_id: Optional[str] = None
    type: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None
    cancelled_by: Optional[str] = None
    cancelled_at: Optional[datetime] = None
    is_justified: Optional[bool] = None


@router.get("/slots/available")
async def get_available_slots(
    start_date: str = Query(...),  # YYYY-MM-DD
    end_date: str = Query(...),    # YYYY-MM-DD
    psychologist_id: str = Depends(get_psychologist_id),
):
    supabase = get_supabase_client()
    
    # 1. Obter configurações do psicólogo (expediente)
    psy_result = supabase.table("psychologists").select("settings").eq("id", psychologist_id).execute()
    settings = psy_result.data[0].get("settings", {}) if psy_result.data else {}
    working_hours = settings.get("working_hours", {"start": "08:00", "end": "18:00"})
    duration = settings.get("consultation_duration_minutes", 50)
    
    start_h, start_m = map(int, working_hours.get("start", "08:00").split(":"))
    end_h, end_m = map(int, working_hours.get("end", "18:00").split(":"))
    
    # 2. Obter pacientes ativos com horário padrão
    patients_result = supabase.table("patients").select("id, name, default_appointment").eq("psychologist_id", psychologist_id).eq("active", True).execute()
    patients = patients_result.data or []
    
    default_slots = {}
    for p in patients:
        default_app = p.get("default_appointment")
        if default_app and isinstance(default_app, dict):
            dow = default_app.get("day_of_week")
            t = default_app.get("time")
            if dow is not None and t:
                default_slots[(int(dow), t)] = {
                    "patient_id": p["id"],
                    "patient_name": p["name"]
                }
                
    # 3. Obter agendamentos concretos no intervalo
    try:
        dt_start = datetime.strptime(start_date, "%Y-%m-%d")
        dt_end = datetime.strptime(end_date, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail="Formato de data inválido. Use AAAA-MM-DD")
        
    start_iso = dt_start.replace(hour=0, minute=0, second=0).isoformat()
    end_iso = dt_end.replace(hour=23, minute=59, second=59).isoformat()
    
    app_result = supabase.table("appointments").select("start_time, patient_id, status").eq("psychologist_id", psychologist_id).gte("start_time", start_iso).lte("start_time", end_iso).execute()
    appointments = app_result.data or []
    
    concrete_slots = {}
    for app in appointments:
        if app.get("status") == "cancelado":
            continue
        try:
            dt_app = datetime.fromisoformat(app["start_time"].replace("Z", "+00:00"))
            date_key = dt_app.strftime("%Y-%m-%d")
            time_key = dt_app.strftime("%H:%M")
            concrete_slots[(date_key, time_key)] = app
        except Exception:
            continue
            
    # Obter nomes dos pacientes pros agendamentos concretos
    patient_ids = list(set(app["patient_id"] for app in appointments if app.get("patient_id")))
    patient_names = {}
    if patient_ids:
        p_names_result = supabase.table("patients").select("id, name").in_("id", patient_ids).execute()
        for p in p_names_result.data or []:
            patient_names[p["id"]] = p["name"]
            
    # 4. Gerar slots diários
    slots = []
    current_date = dt_start
    while current_date <= dt_end:
        date_str = current_date.strftime("%Y-%m-%d")
        dow = current_date.isoweekday()  # 1=Segunda, 7=Domingo
        
        slot_time = current_date.replace(hour=start_h, minute=start_m)
        end_time = current_date.replace(hour=end_h, minute=end_m)
        
        while slot_time < end_time:
            time_str = slot_time.strftime("%H:%M")
            
            occupied_by = None
            status = "vago"
            
            if (date_str, time_str) in concrete_slots:
                app = concrete_slots[(date_str, time_str)]
                p_id = app.get("patient_id")
                status = "ocupado"
                occupied_by = {
                    "patient_id": p_id,
                    "patient_name": patient_names.get(p_id, "Paciente"),
                    "type": "agendamento_concreto"
                }
            elif (dow, time_str) in default_slots:
                def_slot = default_slots[(dow, time_str)]
                status = "ocupado"
                occupied_by = {
                    "patient_id": def_slot["patient_id"],
                    "patient_name": def_slot["patient_name"],
                    "type": "recorrencia_padrao"
                }
                
            slots.append({
                "date": date_str,
                "time": time_str,
                "day_of_week": dow,
                "status": status,
                "occupied_by": occupied_by
            })
            
            slot_time += timedelta(minutes=duration)
            
        current_date += timedelta(days=1)
        
    return slots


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
        raise HTTPException(status_code=409, detail="Slot já está agendado")
    if slot.data[0].get("status") != "agendado":
        raise HTTPException(status_code=409, detail="Slot não está disponível para agendamento")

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


@router.get("/{appointment_id}")
async def get_appointment(
    appointment_id: str,
    psychologist_id: str = Depends(get_psychologist_id),
):
    supabase = get_supabase_client()
    result = (
        supabase.table("appointments")
        .select("*, patient:patients(*)")
        .eq("id", appointment_id)
        .eq("psychologist_id", psychologist_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Consulta não encontrada")
    return result.data[0]


@router.put("/{appointment_id}")
async def update_appointment(
    appointment_id: str,
    update_in: AppointmentUpdate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    supabase = get_supabase_client()
    existing = (
        supabase.table("appointments")
        .select("*")
        .eq("id", appointment_id)
        .eq("psychologist_id", psychologist_id)
        .execute()
    )
    if not existing.data:
        raise HTTPException(status_code=404, detail="Consulta não encontrada")

    data = {}
    if update_in.start_time is not None:
        data["start_time"] = update_in.start_time.isoformat()
    if update_in.end_time is not None:
        data["end_time"] = update_in.end_time.isoformat()
    if update_in.patient_id is not None:
        data["patient_id"] = update_in.patient_id
    if update_in.type is not None:
        data["type"] = update_in.type
    if update_in.notes is not None:
        data["notes"] = update_in.notes
    if update_in.status is not None:
        data["status"] = update_in.status
    if update_in.cancelled_by is not None:
        data["cancelled_by"] = update_in.cancelled_by
    if update_in.cancelled_at is not None:
        data["cancelled_at"] = update_in.cancelled_at.isoformat() if update_in.cancelled_at else None
    if update_in.is_justified is not None:
        data["is_justified"] = update_in.is_justified

    if not data:
        return existing.data[0]

    data["updated_at"] = datetime.now(timezone.utc).isoformat()

    try:
        result = (
            supabase.table("appointments")
            .update(data)
            .eq("id", appointment_id)
            .eq("psychologist_id", psychologist_id)
            .execute()
        )
    except Exception as e:
        err = str(e).lower()
        if "exclusion" in err or "conflicting" in err or "overlap" in err:
            raise HTTPException(status_code=409, detail="Horário conflitante com consulta existente")
        raise

    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to update appointment")
    return result.data[0]


@router.delete("/{appointment_id}")
async def delete_appointment(
    appointment_id: str,
    psychologist_id: str = Depends(get_psychologist_id),
):
    supabase = get_supabase_client()
    result = (
        supabase.table("appointments")
        .select("id")
        .eq("id", appointment_id)
        .eq("psychologist_id", psychologist_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Consulta não encontrada")

    supabase.table("appointments").delete().eq("id", appointment_id).eq("psychologist_id", psychologist_id).execute()
    return {"message": "Consulta removida"}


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
