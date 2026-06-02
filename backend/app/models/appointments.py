"""Appointments Models Module"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict
from datetime import datetime
from .base import BaseIDModel


class PaymentModality:
    """Payment modality constants."""
    PER_SESSION = "por_sessao"
    MONTHLY_PACKAGE = "pacote_mensal"


class PaymentTiming:
    """Payment timing constants."""
    BEFORE = "antes"
    AFTER = "depois"


class InvitationStatus:
    """Invitation status constants."""
    PENDING = "pending"
    ACCEPTED = "accepted"
    EXPIRED = "expired"


class InvitationCreate(BaseModel):
    """Create patient invitation."""
    patient_name: str
    patient_id: Optional[str] = None
    expires_in_hours: int = 72


class AppointmentStatus:
    """Appointment status constants."""
    SCHEDULED = "agendado"
    CONFIRMED = "confirmado"
    IN_PROGRESS = "em_andamento"
    COMPLETED = "concluido"
    CANCELLED = "cancelado"
    NO_SHOW = "faltou"
    RESCHEDULED = "reagendado"


def normalize_appointment_type_label(label: str) -> str:
    """Normalize appointment type label."""
    if not label:
        return "Padrão"
    label = label.strip()
    if not label:
        return "Padrão"
    return label


class Appointment(BaseIDModel):
    """Appointment model."""
    psychologist_id: str
    patient_id: str
    date: str
    hour: str
    duration_minutes: int = 50
    status: str = "agendado"
    type: str = "Padrão"
    notes: Optional[str] = None
    payment_status: str = "pending"
    payment_amount: Optional[float] = None
    payment_method: Optional[str] = None
    cancellation_reason: Optional[str] = None
    reschedule_count: int = 0
    reminder_sent: bool = False
    confirmed_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    cancelled_by: Optional[str] = None
    cancelled_at: Optional[datetime] = None
    is_justified: bool = False
    created_by: Optional[str] = None

    @field_validator("type")
    @classmethod
    def normalize_type(cls, v: str) -> str:
        return normalize_appointment_type_label(v)


class AppointmentCreate(BaseModel):
    """Create appointment DTO."""
    psychologist_id: str
    patient_id: str
    date: str
    hour: str
    duration_minutes: int = 50
    type: Optional[str] = None
    notes: Optional[str] = None


class Invitation(BaseIDModel):
    """Patient invitation model."""
    psychologist_id: str
    patient_id: Optional[str] = None
    patient_name: str
    patient_phone: str
    patient_email: Optional[str] = None
    status: str = "pending"
    token: str
    expires_at: datetime
    accepted_at: Optional[datetime] = None
    created_by: Optional[str] = None
