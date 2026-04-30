"""Admin Billing Matrix Management Module"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner
from app.services.firebase import firebase_service
from app.services.billing_catalog import get_billing_catalog, resolve_plan_pricing, get_plan_by_code
from ._shared import _ensure_owner, _to_iso_deep, _coerce_datetime, _coerce_float, _tomorrow_brt_midnight_utc

router = APIRouter(prefix="/admin/billing-matrix", tags=["admin-billing"])

BILLING_MATRIX_COLLECTION = "billing_matrix_versions"

class AdminBillingMatrixVersionCreatePayload(BaseModel):
    version: str
    plan_code: str
    plan_name: str
    billing_cycle: str = "monthly"
    amount: float
    currency: str = "BRL"
    payment_mode: str = "mock"
    included_tokens_monthly: int = 180000
    token_overage_unit_price: float = 0.000028
    ai_feature_prices: Dict[str, float] = Field(default_factory=dict)
    features_enabled: List[str] = Field(default_factory=list)
    feature_limits: Dict[str, Any] = Field(default_factory=dict)
    effective_from: Optional[str] = None
    effective_to: Optional[str] = None
    status: str = "draft"
    notes: Optional[str] = None

class AdminBillingMatrixVersionUpdatePayload(BaseModel):
    plan_name: Optional[str] = None
    amount: Optional[float] = None
    currency: Optional[str] = None
    included_tokens_monthly: Optional[int] = None
    token_overage_unit_price: Optional[float] = None
    ai_feature_prices: Optional[Dict[str, float]] = None
    features_enabled: Optional[List[str]] = None
    feature_limits: Optional[Dict[str, Any]] = None
    status: Optional[str] = None
    notes: Optional[str] = None

@router.get("")
async def list_billing_versions(status: Optional[str] = None, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    db = firebase_service.db
    query = db.collection(BILLING_MATRIX_COLLECTION)
    if status:
        query = query.where("status", "==", status)
    versions = [{"id": doc.id, **doc.to_dict()} for doc in query.get()]
    return {"versions": _to_iso_deep(versions)}

@router.get("/resolve")
async def resolve_plan(tenant_id: str, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    pricing = resolve_plan_pricing(tenant_id)
    return {"tenant_id": tenant_id, "pricing": pricing}

@router.get("/audit")
async def get_audit_log(version_id: Optional[str] = None, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    db = firebase_service.db
    query = db.collection("billing_matrix_audit").order_by("timestamp", direction="DESCENDING").limit(100)
    if version_id:
        query = query.where("version_id", "==", version_id)
    entries = [{"id": doc.id, **doc.to_dict()} for doc in query.get()]
    return {"entries": _to_iso_deep(entries)}

@router.post("")
async def create_billing_version(payload: AdminBillingMatrixVersionCreatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    db = firebase_service.db
    data = payload.dict()
    data["created_at"] = datetime.now(timezone.utc)
    data["created_by"] = user.get("user_id")
    if payload.effective_from:
        data["effective_from"] = _coerce_datetime(payload.effective_from)
    if payload.effective_to:
        data["effective_to"] = _coerce_datetime(payload.effective_to)
    doc_ref = db.collection(BILLING_MATRIX_COLLECTION).document()
    doc_ref.set(data)
    # Create audit entry
    db.collection("billing_matrix_audit").document().set({
        "version_id": doc_ref.id,
        "action": "created",
        "timestamp": datetime.now(timezone.utc),
        "user_id": user.get("user_id"),
        "data": data,
    })
    return {"id": doc_ref.id, **data}

@router.put("/{version_id}")
async def update_billing_version(version_id: str, payload: AdminBillingMatrixVersionUpdatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    db = firebase_service.db
    doc_ref = db.collection(BILLING_MATRIX_COLLECTION).document(version_id)
    doc = doc_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Version not found")
    update_data = {k: v for k, v in payload.dict(exclude_unset=True).items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc)
    update_data["updated_by"] = user.get("user_id")
    doc_ref.update(update_data)
    # Create audit entry
    db.collection("billing_matrix_audit").document().set({
        "version_id": version_id,
        "action": "updated",
        "timestamp": datetime.now(timezone.utc),
        "user_id": user.get("user_id"),
        "changes": update_data,
    })
    return {"message": "Version updated", "id": version_id}

@router.delete("/{version_id}")
async def delete_billing_version(version_id: str, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    db = firebase_service.db
    doc_ref = db.collection(BILLING_MATRIX_COLLECTION).document(version_id)
    doc = doc_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Version not found")
    data = doc.to_dict()
    if data.get("status") == "effective":
        raise HTTPException(status_code=409, detail="Cannot delete effective version")
    doc_ref.delete()
    # Create audit entry
    db.collection("billing_matrix_audit").document().set({
        "version_id": version_id,
        "action": "deleted",
        "timestamp": datetime.now(timezone.utc),
        "user_id": user.get("user_id"),
    })
    return {"message": "Version deleted", "id": version_id}

@router.post("/seed-defaults")
async def seed_defaults(user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    """Seed default billing plans."""
    _ensure_owner(owner)
    db = firebase_service.db
    default_plans = [
        {"version": "1.0", "plan_code": "free", "plan_name": "Plano Free", "billing_cycle": "monthly", "amount": 0.0},
        {"version": "1.0", "plan_code": "professional", "plan_name": "Plano Professional", "billing_cycle": "monthly", "amount": 197.0},
        {"version": "1.0", "plan_code": "enterprise", "plan_name": "Plano Enterprise", "billing_cycle": "monthly", "amount": 497.0},
    ]
    created = []
    for plan in default_plans:
        data = {**plan, "status": "draft", "created_at": datetime.now(timezone.utc), "created_by": user.get("user_id")}
        doc_ref = db.collection(BILLING_MATRIX_COLLECTION).document()
        doc_ref.set(data)
        created.append({"id": doc_ref.id, **data})
    return {"message": f"Seeded {len(created)} plans", "plans": created}
