from fastapi import APIRouter, HTTPException, Depends
from app.services.firebase import firebase_service
from app.services.auth import get_psychologist_id
from app.services.billing_catalog import apply_plan_defaults
from app.services.mock_payments import MockParty, create_mock_payment_transaction
from typing import List, Optional
from datetime import datetime, timezone, timedelta

router = APIRouter(prefix="/appointments", tags=["appointments"])

from app.models.schemas import Appointment, AppointmentCreate, Patient, Psychologist, AppointmentStatus
# from datetime import timedelta (prevent duplicate if already imported)
from google.cloud.firestore_v1.base_query import FieldFilter

STATUS_ALIASES = {
    "confirmado": AppointmentStatus.CONFIRMED,
    "confirmed": AppointmentStatus.CONFIRMED,
    "canceled": AppointmentStatus.CANCELED,
    "cancelado": AppointmentStatus.CANCELED,
    "noshow": AppointmentStatus.NOSHOW,
    "faltou": AppointmentStatus.NOSHOW,
    "pago": AppointmentStatus.PAID,
    "paid": AppointmentStatus.PAID,
    "draft": AppointmentStatus.DRAFT,
    "pending_confirmation": AppointmentStatus.PENDING_CONFIRMATION,
    "completed": AppointmentStatus.COMPLETED,
}

ALLOWED_STATUSES = {
    AppointmentStatus.DRAFT,
    AppointmentStatus.PENDING_CONFIRMATION,
    AppointmentStatus.CONFIRMED,
    AppointmentStatus.CANCELED,
    AppointmentStatus.COMPLETED,
    AppointmentStatus.NOSHOW,
    AppointmentStatus.PAID,
}

def normalize_status(raw_status: str) -> str:
    status = (raw_status or "").strip().lower()
    return STATUS_ALIASES.get(status, status)


def normalize_appointment_type(raw_type: Optional[str]) -> str:
    normalized = (raw_type or "").strip().lower()
    if normalized == "online":
        return "Online"
    if normalized in {"presencial", "in_person", "in-person", "presential"}:
        return "Presencial"
    return "Presencial"


def resolve_appointment_type_by_mode(raw_type: Optional[str], appointment_mode: Optional[str]) -> str:
    mode = (appointment_mode or "").strip().lower()
    if mode == "online":
        return "Online"
    if mode == "presencial":
        return "Presencial"
    return normalize_appointment_type(raw_type)


def is_before_consultation(payment_timing: Optional[str]) -> bool:
    normalized = (payment_timing or "").strip().lower()
    return normalized in {"antes_da_consulta", "antes_consulta", "before_consultation"}

@router.post("", response_model=str)
@router.post("/", response_model=str)
async def create_appointment(appointment_in: AppointmentCreate, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Creates a new appointment with strict BRD rules:
    1. No conflicts allowed.
    2. Slot must be marked as 'FREE' in therapist availability.
    """
    start_time = appointment_in.start_time

    def _create_in_transaction(transaction):
        # 1. Read therapist settings to calculate slot duration.
        psychologist_ref = firebase_service.db.collection("psychologists").document(psychologist_id)
        psychologist_doc = psychologist_ref.get(transaction=transaction)
        if not psychologist_doc.exists:
            raise HTTPException(status_code=404, detail="Perfil do psicólogo não encontrado.")
        psychologist = Psychologist(**psychologist_doc.to_dict())
        appointment_type = resolve_appointment_type_by_mode(
            appointment_in.type,
            getattr(psychologist.settings, "appointment_mode", "hybrid"),
        )
        duration_minutes = int(getattr(psychologist.settings, "consultation_duration_minutes", 50) or 50)
        end_time = start_time + timedelta(minutes=duration_minutes)

        # 2. Check for conflicts (transactional read).
        query = firebase_service.db.collection("appointments")
        query = query.where(filter=FieldFilter("psychologist_id", "==", psychologist_id))
        query = query.where(filter=FieldFilter("status", "not-in", [AppointmentStatus.CANCELED, AppointmentStatus.NOSHOW]))
        existing_appointments = list(query.stream(transaction=transaction))
        for doc in existing_appointments:
            try:
                existing = Appointment(**doc.to_dict())
            except Exception:
                continue
            # Overlap check: (StartA < EndB) and (EndA > StartB)
            if start_time < existing.end_time and end_time > existing.start_time:
                raise HTTPException(status_code=400, detail="Conflito de agenda: Já existe uma consulta confirmada neste horário.")

        # 3. Check Therapist Availability (Slot Status).
        # Extract day and hour (0=Monday, 6=Sunday for frontend/ISO)
        # Python weekday() returns 0=Mon, 6=Sun
        day_idx = start_time.weekday()
        hour = start_time.hour

        availability = psychologist.settings.availability or {}
        day_avail = availability.get(str(day_idx), {})
        slot_status = day_avail.get(str(hour), "inactive")  # Default to inactive if not defined

        if slot_status != "free":
            status_labels = {"blocked": "Bloqueado", "flexible": "Flexível", "inactive": "Inativo"}
            msg = status_labels.get(slot_status, "Indisponível")
            raise HTTPException(status_code=400, detail=f"Horário indisponível para agendamento. Status atual: {msg}")

        # 4. Create the appointment.
        appointment_payload = appointment_in.model_dump()
        appointment_payload["type"] = appointment_type
        appointment = Appointment(
            **appointment_payload,
            psychologist_id=psychologist_id,
            end_time=end_time,
            status=AppointmentStatus.CONFIRMED
        )

        # Fetch patient name to denormalize and check payment settings
        patient_ref = firebase_service.db.collection("patients").document(appointment.patient_id)
        patient_doc = patient_ref.get(transaction=transaction)
        patient = Patient(**patient_doc.to_dict()) if patient_doc.exists else None

        if patient:
            appointment.patient_name = patient.name
            # Set payment requirement based on patient settings
            if is_before_consultation(patient.payment_timing):
                appointment.payment_required = True

            # Determine amount: use patient value if not specified
            if appointment.amount <= 0:
                appointment.amount = patient.value_per_session

        appointment_ref = firebase_service.db.collection("appointments").document(appointment.id)
        transaction.set(appointment_ref, appointment.model_dump())
        return appointment

    appointment = firebase_service.run_transaction(_create_in_transaction)
    # Audit log (outside transaction)
    firebase_service.log_action(
        user_id=psychologist_id,
        action="CREATE",
        collection="appointments",
        doc_id=appointment.id,
        new_state=appointment.model_dump()
    )
    return appointment.id

@router.get("", response_model=List[Appointment])
@router.get("/", response_model=List[Appointment])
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
            if s_date.tzinfo is None:
                s_date = s_date.replace(tzinfo=timezone.utc)
            e_date = datetime.fromisoformat(end_date)
            if e_date.tzinfo is None:
                e_date = e_date.replace(tzinfo=timezone.utc)
            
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
            if target_date.tzinfo is None:
                target_date = target_date.replace(tzinfo=timezone.utc)
            start_of_day = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_of_day = target_date.replace(hour=23, minute=59, second=59, microsecond=999999)
            
            filters.append(("start_time", ">=", start_of_day))
            filters.append(("start_time", "<=", end_of_day))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use ISO format.")

    appointments = firebase_service.list("appointments", Appointment, filters=filters)
    for app in appointments:
        normalized = normalize_status(app.status)
        if normalized in ALLOWED_STATUSES:
            app.status = normalized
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
    normalized = normalize_status(appointment.status)
    if normalized in ALLOWED_STATUSES:
        appointment.status = normalized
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

from app.models.schemas import FinancialRecord, FinancialRecordType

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
    
    normalized = normalize_status(status)
    if normalized not in ALLOWED_STATUSES:
        raise HTTPException(status_code=400, detail="Status inválido.")

    old_status = (appointment.status or "").lower()
    appointment.status = normalized
    appointment.updated_at = datetime.now(timezone.utc)
    
    # Automation: Handle payment when status is "Pago"
    if appointment.status == AppointmentStatus.PAID and old_status != AppointmentStatus.PAID:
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

                raw_psychologist_doc = firebase_service.db.collection("psychologists").document(psychologist_id).get()
                raw_psychologist = raw_psychologist_doc.to_dict() if raw_psychologist_doc.exists else {}
                psychologist_name = str(raw_psychologist.get("name") or "Psicólogo").strip() or "Psicólogo"
                subscription = raw_psychologist.get("subscription") if isinstance(raw_psychologist.get("subscription"), dict) else {}
                effective_subscription = apply_plan_defaults(subscription)
                fee_included = bool(effective_subscription.get("payment_fee_included"))
                raw_fee_percent = effective_subscription.get("checkout_fee_percent")
                try:
                    parsed_fee_percent = float(raw_fee_percent) if raw_fee_percent is not None else 2.99
                except Exception:
                    parsed_fee_percent = 2.99
                fee_percent = 0.0 if fee_included else max(0.0, min(parsed_fee_percent, 100.0))

                payment_transaction = create_mock_payment_transaction(
                    psychologist_id=psychologist_id,
                    flow_type="patient_session_payment",
                    amount=amount,
                    currency="BRL",
                    payer=MockParty(
                        entity_type="patient",
                        entity_id=appointment.patient_id,
                        display_name=patient.name or "Paciente",
                    ),
                    payee=MockParty(
                        entity_type="psychologist",
                        entity_id=psychologist_id,
                        display_name=psychologist_name,
                    ),
                    description=f"Pagamento de sessão ({appointment.id}) em modo de teste",
                    fee_percent=fee_percent,
                    metadata={
                        "appointment_id": appointment.id,
                        "patient_id": appointment.patient_id,
                        "payment_flow": "patient_to_platform_to_psychologist",
                        "plan_code": effective_subscription.get("platform_plan_code"),
                        "test_mode": True,
                    },
                    reference_key=f"appointment:{appointment.id}",
                    force_status="succeeded",
                )

                security = payment_transaction.get("security") if isinstance(payment_transaction.get("security"), dict) else {}
                confirmation_hash = str(security.get("chain_hash") or "").strip() or None
                signature = str(security.get("signature") or "").strip() or None
                confirmed_at = security.get("confirmed_at")
                
                financial_record = FinancialRecord(
                    psychologist_id=psychologist_id,
                    patient_id=appointment.patient_id,
                    appointment_id=appointment_id, # Hard link
                    amount=amount,
                    description=record_desc,
                    date=datetime.now(timezone.utc),
                    type=FinancialRecordType.REVENUE,
                    payment_transaction_id=payment_transaction.get("id"),
                    payment_flow_type=payment_transaction.get("flow_type"),
                    payment_mode=payment_transaction.get("mode"),
                    payment_status=payment_transaction.get("status"),
                    payment_confirmed_at=confirmed_at,
                    payment_confirmation_hash=confirmation_hash,
                    payment_signature=signature,
                    payment_integrity_ok=True if confirmation_hash and signature else None,
                )
                firebase_service.create("financial_records", financial_record, user_id=psychologist_id)
    
    firebase_service.update("appointments", appointment_id, appointment, user_id=psychologist_id)
    return appointment
