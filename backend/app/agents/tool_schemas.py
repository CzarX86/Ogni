from datetime import date
from pydantic import BaseModel, Field


class ProposeSlotsRequest(BaseModel):
    patient_id: str = Field(..., min_length=3, max_length=120)
    from_date: date
    to_date: date
    duration_minutes: int = Field(default=50, ge=15, le=120)
    timezone: str = Field(default="America/Sao_Paulo", min_length=3, max_length=80)


class ProposeSlotsResponse(BaseModel):
    slots: list[dict] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class CreatePatientRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    phone: str | None = Field(default=None, max_length=40)
    email: str | None = Field(default=None, max_length=200)
    cpf: str | None = Field(default=None, max_length=32)


class SendWhatsAppMessageRequest(BaseModel):
    number: str = Field(..., min_length=8, max_length=24)
    message: str = Field(..., min_length=1, max_length=4000)
