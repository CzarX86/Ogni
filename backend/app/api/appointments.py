from fastapi import APIRouter, HTTPException, Depends
from app.services.firebase import firebase_service
from app.services.auth import get_psychologist_id
from app.models.schemas import Appointment
from typing import List, Optional
from datetime import datetime

router = APIRouter(prefix="/appointments", tags=["appointments"])

from app.models.schemas import Appointment, AppointmentCreate, Patient
from datetime import timedelta

@router.post("", response_model=str)
async def create_appointment(appointment_in: AppointmentCreate, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Creates a new appointment with strict BRD rules:
    1. No conflicts allowed.
    2. Slot must be marked as 'FREE' in therapist availability.
    """
    # 1. Check for conflicts
    # We define a session as 50 minutes (standard in BRD/App)
    start_time = appointment_in.start_time
    end_time = start_time + timedelta(minutes=50)
    
    existing_filters = [
        ("psychologist_id", "==", psychologist_id),
        ("status", "not-in", ["canceled", "noshow"])
    ]
    existing_appointments = firebase_service.list("appointments", Appointment, filters=existing_filters)
    
    for existing in existing_appointments:
        # Overlap check: (StartA < EndB) and (EndA > StartB)
        if start_time < existing.end_time and end_time > existing.start_time:
            raise HTTPException(status_code=400, detail="Conflito de agenda: Já existe uma consulta confirmada neste horário.")

    # 2. Check Therapist Availability (Slot Status)
    psychologist = firebase_service.get("psychologists", psychologist_id, Psychologist)
    if not psychologist:
         raise HTTPException(status_code=404, detail="Perfil do psicólogo não encontrado.")
    
    # Extract day and hour (0=Monday, 6=Sunday for frontend/ISO)
    # Python weekday() returns 0=Mon, 6=Sun
    day_idx = start_time.weekday()
    hour = start_time.hour
    
    availability = psychologist.settings.availability or {}
    day_avail = availability.get(str(day_idx), {})
    slot_status = day_avail.get(str(hour), "inactive") # Default to inactive if not defined
    
    if slot_status != "free":
        status_labels = {"blocked": "Bloqueado", "flexible": "Flexível", "inactive": "Inativo"}
        msg = status_labels.get(slot_status, "Indisponível")
        raise HTTPException(status_code=400, detail=f"Horário indisponível para agendamento. Status atual: {msg}")

    # 3. Create the appointment
    appointment = Appointment(
        **appointment_in.dict(),
        psychologist_id=psychologist_id,
        end_time=end_time,
        status="Confirmado"
    )
    
    # Fetch patient name to denormalize and check payment settings
    patient = firebase_service.get("patients", appointment.patient_id, Patient)
    if patient:
        appointment.patient_name = patient.name
        # Set payment requirement based on patient settings
        from app.models.schemas import PaymentTiming
        if patient.payment_timing == PaymentTiming.BEFORE_CONSULTATION:
            appointment.payment_required = True
        
        # Determine amount: use patient value if not specified
        if appointment.amount <= 0:
            appointment.amount = patient.value_per_session
    
    appointment_id = firebase_service.create("appointments", appointment, user_id=psychologist_id)
    return appointment_id

@router.get("", response_model=List[Appointment])
async def list_appointments(
    date: Optional[str] = None, 
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    psychologist_id: str = Depends(get_psychologist_id)
):
    """
    Lists appointments for the psychologist. 
    Optionally filters by:
    - date: specific day (ISO format)
    - start_date & end_date: inclusive range (ISO format)
    """
    filters = [("psychologist_id", "==", psychologist_id)]
    
    if start_date and end_date:
        try:
            s_date = datetime.fromisoformat(start_date)
            e_date = datetime.fromisoformat(end_date)
            
            # Ensure full day coverage if times are not provided or zeroed
            start_range = s_date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_range = e_date.replace(hour=23, minute=59, second=59, microsecond=999999)
            
            filters.append(("start_time", ">=", start_range))
            filters.append(("start_time", "<=", end_range))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use ISO format (YYYY-MM-DD).")
            
    elif date:
        # Assuming date is stored as ISO string or we filter by start range
        # For MVP, we'll do a simple string match if date is passed as 'YYYY-MM-DD'
        # Actually our schema uses datetime. We'll filter based on start/end of day.
        try:
            target_date = datetime.fromisoformat(date)
            start_of_day = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_of_day = target_date.replace(hour=23, minute=59, second=59, microsecond=999999)
            
            filters.append(("start_time", ">=", start_of_day))
            filters.append(("start_time", "<=", end_of_day))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use ISO format.")

    appointments = firebase_service.list("appointments", Appointment, filters=filters)
    # Sort by start_time locally
    appointments.sort(key=lambda x: x.start_time)
    return appointments

@router.get("/{appointment_id}", response_model=Appointment)
async def get_appointment(appointment_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Gets details of a specific appointment.
    """
    appointment = firebase_service.get("appointments", appointment_id, Appointment)
    if not appointment or appointment.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return appointment

@router.delete("/{appointment_id}")
async def delete_appointment(appointment_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Deletes an appointment.
    """
    appointment = firebase_service.get("appointments", appointment_id, Appointment)
    if not appointment or appointment.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Appointment not found")
    
    firebase_service.delete("appointments", appointment_id, user_id=psychologist_id)
    return {"status": "deleted"}

from app.models.schemas import FinancialRecord, FinancialRecordType, AppointmentStatus

@router.patch("/{appointment_id}", response_model=Appointment)
async def update_appointment_status(
    appointment_id: str, 
    status: str, 
    psychologist_id: str = Depends(get_psychologist_id)
):
    """
    Updates the status of an appointment.
    If status is changed to 'Pago':
    - For per-session patients: creates a financial record
    - For package patients: we don't automatically create a record (posthumous billing)
    """
    appointment = firebase_service.get("appointments", appointment_id, Appointment)
    if not appointment or appointment.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Appointment not found")
    
    old_status = appointment.status
    appointment.status = status
    appointment.updated_at = datetime.utcnow()
    
    # Automation: Handle payment when status is "Pago"
    if status.lower() == "pago" and old_status.lower() != "pago":
        from app.models.schemas import PaymentModality, FinancialRecord, FinancialRecordType
        patient = firebase_service.get("patients", appointment.patient_id, Patient)
        
        appointment.payment_confirmed = True
        
        if patient:
            # Check payment modality
            if patient.payment_modality == PaymentModality.MONTHLY_PACKAGE:
                # Monthly packages: the user handles billing manually or postponed
                # We don't create individual records per session
                pass
            else:
                # Per-session payment: create financial record
                record_desc = f"Sessão: {appointment.patient_name or 'Paciente'}"
                
                # Determine amount: use appointment amount or patient value
                amount = appointment.amount
                if amount <= 0:
                    amount = patient.value_per_session
                
                financial_record = FinancialRecord(
                    psychologist_id=psychologist_id,
                    patient_id=appointment.patient_id,
                    appointment_id=appointment_id, # Hard link
                    amount=amount,
                    description=record_desc,
                    date=datetime.utcnow(),
                    type=FinancialRecordType.REVENUE
                )
                firebase_service.create("financial_records", financial_record, user_id=psychologist_id)
    
    firebase_service.update("appointments", appointment_id, appointment, user_id=psychologist_id)
    return appointment
