"""Psychologist Models Module"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict
from .base import BaseIDModel, UIPreferences, AIUIPermissions


class PsychologistSettings(BaseModel):
    """Psychologist Settings."""
    ai_model: str = "gpt-4o-mini"
    ai_model_routing: Dict[str, str] = Field(default_factory=dict)
    ai_ui_permissions: AIUIPermissions = Field(default_factory=AIUIPermissions)
    appointment_mode: str = "hybrid"
    working_hours: Dict = Field(default_factory=lambda: {"start": "08:00", "end": "18:00"})
    timezone: str = "America/Sao_Paulo"
    consultation_duration_minutes: int = 50
    cancellation_policy: str = "Padrão: 24h de antecedência para cancelamento gratuito."
    reminder_rules: List[Dict] = Field(default_factory=lambda: [
        {"type": "whatsapp", "timing": 24, "unit": "hours"},
        {"type": "whatsapp", "timing": 1, "unit": "hours"}
    ])
    availability: Dict = Field(default_factory=dict)
    whatsapp: Dict = Field(default_factory=dict)
    ui: UIPreferences = Field(default_factory=UIPreferences)
    ui_by_perspective: Dict[str, UIPreferences] = Field(default_factory=dict)

    @field_validator("consultation_duration_minutes")
    @classmethod
    def validate_consultation_duration(cls, v: int) -> int:
        if v < 30 or v > 120:
            raise ValueError("consultation_duration_minutes deve estar entre 30 e 120")
        return v

    @field_validator("appointment_mode")
    @classmethod
    def validate_appointment_mode(cls, v: str) -> str:
        normalized = (v or "").strip().lower()
        if normalized not in {"online", "presencial", "hybrid"}:
            return "hybrid"
        return normalized


class PsychologistSubscription(BaseModel):
    """Psychologist Subscription."""
    plan_name: str = "Plano Professional"
    status: str = "inactive"
    billing_cycle: str = "monthly"
    amount: float = 0.0
    currency: str = "BRL"
    platform_plan_code: Optional[str] = None
    payment_mode: str = "mock"
    payment_fee_included: bool = False
    checkout_fee_percent: float = 2.99
    included_tokens_monthly: int = 180000
    token_overage_unit_price: float = 0.000028
    accountant_payout_fee_percent: float = 1.50
    ai_feature_prices: Dict[str, float] = Field(default_factory=dict)
    started_at: Optional[str] = None
    next_billing_date: Optional[str] = None
    trial_ends_at: Optional[str] = None
    cancel_at_period_end: bool = False
    payment_method_brand: Optional[str] = None
    payment_method_last4: Optional[str] = None
    customer_portal_url: Optional[str] = None


class Psychologist(BaseIDModel):
    """Psychologist Profile."""
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    crp: Optional[str] = None
    specialties: List[str] = Field(default_factory=list)
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    avatar_source: Optional[str] = None
    avatar_custom_url: Optional[str] = None
    avatar_whatsapp_url: Optional[str] = None
    avatar_email_url: Optional[str] = None
    setup_completed: bool = False
    settings: PsychologistSettings = Field(default_factory=PsychologistSettings)
    subscription: PsychologistSubscription = Field(default_factory=PsychologistSubscription)
