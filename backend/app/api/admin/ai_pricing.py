"""Admin AI Pricing Management Module"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner
from app.services.supabase import get_supabase_client
from ._shared import _ensure_owner, _to_iso_deep, _coerce_datetime, _coerce_float

router = APIRouter(prefix="/admin/ai-pricing", tags=["admin-ai-pricing"])

AI_PRICING_TABLE = "ai_pricing"

class AdminAIModelPricingCreatePayload(BaseModel):
    model_id: str
    provider: str
    input_price_per_1k: float
    output_price_per_1k: float
    currency: str = "USD"
    effective_from: Optional[str] = None

class AdminAIModelPricingUpdatePayload(BaseModel):
    input_price_per_1k: Optional[float] = None
    output_price_per_1k: Optional[float] = None
    currency: Optional[str] = None
    effective_from: Optional[str] = None

@router.get("")
async def list_pricing(model_id: Optional[str] = None, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    query = supabase.table(AI_PRICING_TABLE).select("*")
    if model_id:
        query = query.eq("model_id", model_id)
    result = query.execute()
    rules = result.data or []
    return {"rules": _to_iso_deep(rules)}

@router.post("")
async def create_pricing(payload: AdminAIModelPricingCreatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    data = {
        "model_id": payload.model_id,
        "input_price": payload.input_price_per_1k,
        "output_price": payload.output_price_per_1k,
        "effective_from": _coerce_datetime(payload.effective_from) if payload.effective_from else datetime.now(timezone.utc),
    }
    result = supabase.table(AI_PRICING_TABLE).insert(data).execute()
    created = result.data[0] if result.data else data
    return {"id": created.get("id"), **created}

@router.put("/{rule_id}")
async def update_pricing(rule_id: str, payload: AdminAIModelPricingUpdatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    existing = supabase.table(AI_PRICING_TABLE).select("id").eq("id", rule_id).execute()
    if not existing.data:
        raise HTTPException(status_code=404, detail="Pricing rule not found")

    update_data = {}
    if payload.input_price_per_1k is not None:
        update_data["input_price"] = payload.input_price_per_1k
    if payload.output_price_per_1k is not None:
        update_data["output_price"] = payload.output_price_per_1k
    if payload.effective_from is not None:
        update_data["effective_from"] = _coerce_datetime(payload.effective_from)

    if update_data:
        supabase.table(AI_PRICING_TABLE).update(update_data).eq("id", rule_id).execute()

    return {"message": "Pricing updated", "id": rule_id}

@router.delete("/{rule_id}")
async def delete_pricing(rule_id: str, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    existing = supabase.table(AI_PRICING_TABLE).select("id").eq("id", rule_id).execute()
    if not existing.data:
        raise HTTPException(status_code=404, detail="Pricing rule not found")
    supabase.table(AI_PRICING_TABLE).delete().eq("id", rule_id).execute()
    return {"message": "Pricing deleted", "id": rule_id}
