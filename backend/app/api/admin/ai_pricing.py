"""Admin AI Pricing Management Module"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner
from app.services.firebase import firebase_service
from ._shared import _ensure_owner, _to_iso_deep, _coerce_datetime, _coerce_float

router = APIRouter(prefix="/admin/ai-pricing", tags=["admin-ai-pricing"])

AI_PRICING_COLLECTION = "ai_model_pricing"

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
    db = firebase_service.db
    query = db.collection(AI_PRICING_COLLECTION)
    if model_id:
        query = query.where("model_id", "==", model_id)
    rules = [{"id": doc.id, **doc.to_dict()} for doc in query.get()]
    return {"rules": _to_iso_deep(rules)}

@router.post("")
async def create_pricing(payload: AdminAIModelPricingCreatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    db = firebase_service.db
    data = payload.dict()
    data["created_at"] = datetime.now(timezone.utc)
    if payload.effective_from:
        data["effective_from"] = _coerce_datetime(payload.effective_from)
    doc_ref = db.collection(AI_PRICING_COLLECTION).document()
    doc_ref.set(data)
    return {"id": doc_ref.id, **data}

@router.put("/{rule_id}")
async def update_pricing(rule_id: str, payload: AdminAIModelPricingUpdatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    db = firebase_service.db
    doc_ref = db.collection(AI_PRICING_COLLECTION).document(rule_id)
    if not doc_ref.get().exists:
        raise HTTPException(status_code=404, detail="Pricing rule not found")
    update_data = {k: v for k, v in payload.dict(exclude_unset=True).items() if v is not None}
    if update_data.get("effective_from"):
        update_data["effective_from"] = _coerce_datetime(update_data["effective_from"])
    doc_ref.update(update_data)
    return {"message": "Pricing updated", "id": rule_id}

@router.delete("/{rule_id}")
async def delete_pricing(rule_id: str, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    db = firebase_service.db
    doc_ref = db.collection(AI_PRICING_COLLECTION).document(rule_id)
    if not doc_ref.get().exists:
        raise HTTPException(status_code=404, detail="Pricing rule not found")
    doc_ref.delete()
    return {"message": "Pricing deleted", "id": rule_id}
