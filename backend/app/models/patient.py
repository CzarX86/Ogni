"""Patient Models Module"""
from pydantic import BaseModel, Field, field_validator, EmailStr
from typing import Optional, List, Dict
from datetime import datetime
from .base import BaseIDModel, validate_cpf_algo


class InvitationStatus:
    """Invitation status constants."""
    PENDING = "pending"
    ACCEPTED = "accepted"
    EXPIRED = "expired"


class InvitationRegister(BaseModel):
    """Patient invitation registration."""
    patient_name: str
    patient_phone: str
    patient_email: Optional[str] = None
    patient_cpf: Optional[str] = None
    patient_birthdate: Optional[str] = None
    patient_gender: Optional[str] = None
    patient_address: Optional[str] = None
    patient_city: Optional[str] = None
    patient_state: Optional[str] = None


class PatientCreate(BaseModel):
    """Patient creation DTO."""
    psychologist_id: str
    name: str
    phone: str
    email: Optional[EmailStr] = None
    cpf: Optional[str] = None
    birthdate: Optional[str] = None
    gender: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    occupation: Optional[str] = None
    marital_status: Optional[str] = None
    payment_modality: str = "por_sessao"
    payment_timing: str = "depois"
    session_value: Optional[float] = None
    notes: Optional[str] = None
    default_appointment: Optional[Dict] = None
    discharge_date: Optional[str] = None

    @field_validator("cpf")
    @classmethod
    def validate_cpf(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = v.strip()
        if not v:
            return None
        if not validate_cpf_algo(v):
            raise ValueError("CPF inválido")
        return v


class Patient(BaseIDModel):
    """Patient Profile."""
    psychologist_id: str
    name: str
    phone: str
    email: Optional[str] = None
    cpf: Optional[str] = None
    birthdate: Optional[str] = None
    gender: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    occupation: Optional[str] = None
    marital_status: Optional[str] = None
    payment_modality: str = "por_sessao"
    payment_timing: str = "depois"
    session_value: Optional[float] = None
    notes: Optional[str] = None
    active: bool = True
    contract_accepted: bool = False
    contract_acceptances: List[Dict] = Field(default_factory=list)
    created_by: Optional[str] = None
    source: str = "manual"
    tags: List[str] = Field(default_factory=list)
    custom_fields: Dict[str, str] = Field(default_factory=dict)
    lgpd_consent: bool = False
    lgpd_consent_date: Optional[datetime] = None
    default_appointment: Optional[Dict] = None
    discharge_date: Optional[str] = None

    @field_validator("cpf")
    @classmethod
    def validate_cpf(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = v.strip()
        if not v:
            return None
        if not validate_cpf_algo(v):
            raise ValueError("CPF inválido")
        return v
