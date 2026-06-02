"""Psychologist Models Module"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from .base import BaseIDModel
from .schemas import PsychologistSettings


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
