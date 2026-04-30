"""Admin Onboarding FAQ Management Module"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner
from app.services.firebase import firebase_service
from app.services.ai_model_factory import create_ai_model
from app.services.ai_execution import run_sync_with_deadline
from ._shared import _ensure_owner, _to_iso_deep, _coerce_datetime

router = APIRouter(prefix="/admin/onboarding-faq", tags=["admin-onboarding"])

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
    db = firebase_service.db
    query = db.collection("onboarding_faq").where("archived", "==", archived)
    items = [{"id": doc.id, **doc.to_dict()} for doc in query.get()]
    return {"items": _to_iso_deep(items)}

@router.post("")
async def create_faq(payload: AdminOnboardingFaqCreatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    db = firebase_service.db
    data = payload.dict()
    data["created_at"] = datetime.now(timezone.utc)
    doc_ref = db.collection("onboarding_faq").document()
    doc_ref.set(data)
    return {"id": doc_ref.id, **data}

@router.put("/{item_id}")
async def update_faq(item_id: str, payload: AdminOnboardingFaqUpdatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    db = firebase_service.db
    doc_ref = db.collection("onboarding_faq").document(item_id)
    if not doc_ref.get().exists:
        raise HTTPException(status_code=404, detail="FAQ item not found")
    update_data = {k: v for k, v in payload.dict(exclude_unset=True).items() if v is not None}
    doc_ref.update(update_data)
    return {"message": "FAQ updated", "id": item_id}

@router.post("/reorder")
async def reorder_faq(payload: AdminOnboardingFaqReorderPayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    db = firebase_service.db
    batch = db.batch()
    for item in payload.items:
        doc_ref = db.collection("onboarding_faq").document(item.id)
        batch.update(doc_ref, {"step": item.step, "order": item.order})
    batch.commit()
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
