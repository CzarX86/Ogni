"""Finance Mock Payments Module"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner, resolve_tenant_id
from app.services.supabase import get_supabase_client
from app.services.mock_payments import create_mock_subscription_payment
from ._shared import _ensure_owner, _to_iso_deep, _coerce_datetime

router = APIRouter(prefix="/finance/mock", tags=["finance-mock"])


class MockSubscriptionPaymentPayload(BaseModel):
    plan_code: str = "professional"
    amount: float = 197.0
    payment_method: str = "pix"


@router.post("/subscription")
async def create_mock_subscription(
    payload: MockSubscriptionPaymentPayload,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Create mock subscription payment (testing only)."""
    _ensure_owner(owner)

    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    payment_data = {
        "psychologist_id": tenant_id,
        "type": "receita",
        "amount": payload.amount,
        "description": f"Assinatura {payload.plan_code}",
        "category": "subscription",
        "payment_method": payload.payment_method,
        "payment_status": "paid",
        "paid_at": datetime.now(timezone.utc).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "mock": True,
    }

    result = supabase.table("financial_records").insert(payment_data).execute()
    created = result.data[0] if result.data else payment_data

    # Update subscription
    supabase.table("psychologists").update({
        "subscription.status": "active",
        "subscription.plan_code": payload.plan_code,
        "subscription.amount": payload.amount,
        "subscription.next_billing_date": datetime.now(timezone.utc).replace(day=1).isoformat(),
    }).eq("id", tenant_id).execute()

    return {"message": "Mock subscription created", "payment": {"id": created.get("id"), **created}}


@router.post("/reset")
async def reset_mock_data(user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    """Reset mock financial data (testing only)."""
    _ensure_owner(owner)

    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    # Delete mock financial records
    result = supabase.table("financial_records").delete().eq("psychologist_id", tenant_id).eq("mock", True).execute()
    deleted_count = len(result.data or [])

    return {"message": f"Deleted {deleted_count} mock records"}
