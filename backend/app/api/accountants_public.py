"""Public accountant leads API.

This module exposes a lightweight public endpoint used by marketing
or signup forms to submit accountant lead information. Submitted leads
are normalized and stored in PostgreSQL via supabase-py.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field

from app.services.supabase import get_supabase_client


router = APIRouter(prefix="/public/accountants", tags=["public-accountants"])


class AccountantLeadCreatePayload(BaseModel):
    """Payload for creating an accountant lead.

    Attributes:
        name: Human-readable name of the contact or responsible person.
        email: Contact e-mail (validated as an email address).
        phone: Optional phone number (free-form string).
        office_name: Optional office/company name.
        city: Optional city name.
        pricing_model: Pricing model identifier (defaults to "por_psicologo").
        price_per_psychologist: Optional numeric price per psychologist.
        monthly_capacity: Optional monthly capacity (integer).
        services: List of service identifiers or free-form labels.
        notes: Optional free-form notes up to 1000 characters.
        referral_source: Optional referral source label.

    Validation rules are enforced via Pydantic Field constraints.
    """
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
    """Create a new accountant lead.

    Validates numeric fields for non-negativity, normalizes string fields,
    inserts into the "accountant_leads" table via Supabase,
    and returns a confirmation payload containing the generated lead id.

    Args:
        payload: An ``AccountantLeadCreatePayload`` instance with lead data.

    Returns:
        A dict with keys ``message``, ``lead_id`` and ``created_at`` (ISO string).

    Raises:
        HTTPException: If numeric fields are negative.
    """
    normalized_price = payload.price_per_psychologist
    if normalized_price is not None and normalized_price < 0:
        raise HTTPException(status_code=400, detail="O valor por psicólogo não pode ser negativo.")

    normalized_capacity = payload.monthly_capacity
    if normalized_capacity is not None and normalized_capacity < 0:
        raise HTTPException(status_code=400, detail="A capacidade mensal não pode ser negativa.")

    now = datetime.now(timezone.utc)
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
    supabase = get_supabase_client()
    supabase.table("accountant_leads").insert(doc).execute()

    return {
        "message": "Proposta enviada com sucesso. Entraremos em contato em breve.",
        "lead_id": lead_id,
        "created_at": now.isoformat(),
    }
