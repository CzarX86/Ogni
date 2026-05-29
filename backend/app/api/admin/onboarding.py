"""Admin Onboarding FAQ Management Module"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner
from app.services.supabase import get_supabase_client
from app.services.ai_model_factory import create_ai_model
from app.services.ai_execution import run_sync_with_deadline
from ._shared import _ensure_owner, _to_iso_deep, _coerce_datetime

router = APIRouter(prefix="/admin/onboarding-faq", tags=["admin-onboarding"])

ONBOARDING_FAQ_TABLE = "onboarding_faq"

class AdminOnboardingFaqCreatePayload(BaseModel):
    step: int = Field(..., ge=1, le=5)
    question: str
    answer: str
    aliases: List[str] = Field(default_factory=list)
    order: int = 0
    status: str = "active"

class AdminOnboardingFaqUpdatePayload(BaseModel):
    question: Optional[str] = None
    answer: Optional[str] = None
    aliases: Optional[List[str]] = None
    order: Optional[int] = None
    status: Optional[str] = None

class AdminOnboardingFaqReorderEntryPayload(BaseModel):
    id: str
    step: int
    order: int

class AdminOnboardingFaqReorderPayload(BaseModel):
    items: List[AdminOnboardingFaqReorderEntryPayload]

class AdminOnboardingFaqBrainstormPayload(BaseModel):
    step: int
    count: int = 5
    goal: Optional[str] = None


@router.get("")
async def list_faq(archived: bool = False, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    query = supabase.table(ONBOARDING_FAQ_TABLE).select("*").eq("is_archived", archived)
    result = query.execute()
    items = result.data or []
    return {"items": _to_iso_deep(items)}


@router.post("")
async def create_faq(payload: AdminOnboardingFaqCreatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    data = {
        "step": payload.step,
        "title": payload.question,
        "content": payload.answer,
        "aliases": payload.aliases,
        "order": payload.order,
        "is_archived": payload.status == "archived",
    }
    result = supabase.table(ONBOARDING_FAQ_TABLE).insert(data).execute()
    created = result.data[0] if result.data else data
    return {"id": created.get("id"), **created}


@router.put("/{item_id}")
async def update_faq(item_id: str, payload: AdminOnboardingFaqUpdatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    existing = supabase.table(ONBOARDING_FAQ_TABLE).select("id").eq("id", item_id).execute()
    if not existing.data:
        raise HTTPException(status_code=404, detail="FAQ item not found")

    update_data = {}
    if payload.question is not None:
        update_data["title"] = payload.question
    if payload.answer is not None:
        update_data["content"] = payload.answer
    if payload.aliases is not None:
        update_data["aliases"] = payload.aliases
    if payload.order is not None:
        update_data["order"] = payload.order
    if payload.status is not None:
        update_data["is_archived"] = payload.status == "archived"

    if update_data:
        supabase.table(ONBOARDING_FAQ_TABLE).update(update_data).eq("id", item_id).execute()

    return {"message": "FAQ updated", "id": item_id}


@router.post("/reorder")
async def reorder_faq(payload: AdminOnboardingFaqReorderPayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    for item in payload.items:
        supabase.table(ONBOARDING_FAQ_TABLE).update({
            "step": item.step,
            "order": item.order,
        }).eq("id", item.id).execute()
    return {"message": "Items reordered", "count": len(payload.items)}


@router.post("/brainstorm")
async def brainstorm_faq(payload: AdminOnboardingFaqBrainstormPayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    try:
        model = create_ai_model(model_id="gpt-4o-mini", provider=None, raise_on_missing_key=False)
        prompt = f"Generate {payload.count} FAQ questions for onboarding step {payload.step}. Goal: {payload.goal or 'Help new users'}"
        response = run_sync_with_deadline(lambda m=model: m.generate_message([{"role": "user", "content": prompt}]), deadline_seconds=30)
        return {"suggestions": response.content if response else []}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI error: {str(e)}")
