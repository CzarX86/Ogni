from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field

from app.services.firebase import firebase_service


router = APIRouter(prefix="/public/accountants", tags=["public-accountants"])


class AccountantLeadCreatePayload(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=30)
    office_name: Optional[str] = Field(default=None, max_length=120)
    city: Optional[str] = Field(default=None, max_length=80)
    pricing_model: str = Field(default="por_psicologo", max_length=40)
    price_per_psychologist: Optional[float] = None
    monthly_capacity: Optional[int] = None
    services: List[str] = Field(default_factory=list)
    notes: Optional[str] = Field(default=None, max_length=1000)
    referral_source: Optional[str] = Field(default=None, max_length=100)


@router.post("/lead")
async def create_accountant_lead(payload: AccountantLeadCreatePayload):
    normalized_price = payload.price_per_psychologist
    if normalized_price is not None and normalized_price < 0:
        raise HTTPException(status_code=400, detail="O valor por psicólogo não pode ser negativo.")

    normalized_capacity = payload.monthly_capacity
    if normalized_capacity is not None and normalized_capacity < 0:
        raise HTTPException(status_code=400, detail="A capacidade mensal não pode ser negativa.")

    now = datetime.utcnow()
    lead_id = str(uuid.uuid4())
    doc: Dict[str, Any] = {
        "id": lead_id,
        "name": payload.name.strip(),
        "email": str(payload.email).strip().lower(),
        "phone": (payload.phone or "").strip() or None,
        "office_name": (payload.office_name or "").strip() or None,
        "city": (payload.city or "").strip() or None,
        "pricing_model": (payload.pricing_model or "por_psicologo").strip().lower(),
        "price_per_psychologist": normalized_price,
        "monthly_capacity": normalized_capacity,
        "services": [service.strip() for service in payload.services if isinstance(service, str) and service.strip()],
        "notes": (payload.notes or "").strip() or None,
        "referral_source": (payload.referral_source or "").strip() or None,
        "status": "new",
        "created_at": now,
        "updated_at": now,
    }
    firebase_service.db.collection("accountant_leads").document(lead_id).set(doc)

    return {
        "message": "Proposta enviada com sucesso. Entraremos em contato em breve.",
        "lead_id": lead_id,
        "created_at": now.isoformat(),
    }
