"""Admin Billing Matrix Management Module

Migrated from firebase_service to supabase-py.
billing_matrix_audit remains in Firestore (no Supabase table yet).
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner
from app.services.supabase import get_supabase_client
from app.services.firebase import firebase_service
from app.services.billing_catalog import get_billing_catalog, resolve_plan_pricing, get_plan_by_code
from ._shared import _ensure_owner, _to_iso_deep, _coerce_datetime, _coerce_float, _tomorrow_brt_midnight_utc

router = APIRouter(prefix="/admin/billing-matrix", tags=["admin-billing"])

BILLING_MATRIX_TABLE = "billing_matrix"
BILLING_MATRIX_AUDIT_COLLECTION = "billing_matrix_audit"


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
    supabase = get_supabase_client()
    query = supabase.table(BILLING_MATRIX_TABLE).select("*")
    if status:
        query = query.eq("status", status)
    result = query.execute()
    versions = result.data or []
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
    query = db.collection(BILLING_MATRIX_AUDIT_COLLECTION).order_by("timestamp", direction="DESCENDING").limit(100)
    if version_id:
        query = query.where("version_id", "==", version_id)
    entries = [{"id": doc.id, **doc.to_dict()} for doc in query.get()]
    return {"entries": _to_iso_deep(entries)}


@router.post("")
async def create_billing_version(payload: AdminBillingMatrixVersionCreatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    data = {
        "plan_code": payload.plan_code,
        "effective_from": _coerce_datetime(payload.effective_from).date() if payload.effective_from else datetime.now(timezone.utc).date(),
        "version": int(payload.version) if payload.version.isdigit() else 1,
        "rules": {
            "plan_name": payload.plan_name,
            "billing_cycle": payload.billing_cycle,
            "amount": payload.amount,
            "currency": payload.currency,
            "payment_mode": payload.payment_mode,
            "included_tokens_monthly": payload.included_tokens_monthly,
            "token_overage_unit_price": payload.token_overage_unit_price,
            "ai_feature_prices": payload.ai_feature_prices,
            "features_enabled": payload.features_enabled,
            "feature_limits": payload.feature_limits,
            "effective_to": payload.effective_to,
            "status": payload.status,
            "notes": payload.notes,
        },
    }
    result = supabase.table(BILLING_MATRIX_TABLE).insert(data).execute()
    created = result.data[0] if result.data else data

    # Create audit entry in Firestore (no Supabase table yet)
    db = firebase_service.db
    db.collection(BILLING_MATRIX_AUDIT_COLLECTION).document().set({
        "version_id": created.get("id"),
        "action": "created",
        "timestamp": datetime.now(timezone.utc),
        "user_id": user.get("user_id"),
        "data": payload.dict(),
    })

    return {"id": created.get("id"), **payload.dict()}


@router.put("/{version_id}")
async def update_billing_version(version_id: str, payload: AdminBillingMatrixVersionUpdatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    existing = supabase.table(BILLING_MATRIX_TABLE).select("*").eq("id", version_id).execute()
    if not existing.data:
        raise HTTPException(status_code=404, detail="Version not found")

    current = existing.data[0]
    rules = current.get("rules") or {}
    update_data = {}
    for field in ["plan_name", "billing_cycle", "amount", "currency", "payment_mode",
                   "included_tokens_monthly", "token_overage_unit_price", "ai_feature_prices",
                   "features_enabled", "feature_limits", "status", "notes"]:
        val = getattr(payload, field, None)
        if val is not None:
            rules[field] = val

    update_data["rules"] = rules
    supabase.table(BILLING_MATRIX_TABLE).update(update_data).eq("id", version_id).execute()

    # Create audit entry in Firestore
    db = firebase_service.db
    db.collection(BILLING_MATRIX_AUDIT_COLLECTION).document().set({
        "version_id": version_id,
        "action": "updated",
        "timestamp": datetime.now(timezone.utc),
        "user_id": user.get("user_id"),
        "changes": payload.dict(exclude_unset=True),
    })

    return {"message": "Version updated", "id": version_id}


@router.delete("/{version_id}")
async def delete_billing_version(version_id: str, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    existing = supabase.table(BILLING_MATRIX_TABLE).select("*").eq("id", version_id).execute()
    if not existing.data:
        raise HTTPException(status_code=404, detail="Version not found")

    current = existing.data[0]
    rules = current.get("rules") or {}
    if rules.get("status") == "effective":
        raise HTTPException(status_code=409, detail="Cannot delete effective version")

    supabase.table(BILLING_MATRIX_TABLE).delete().eq("id", version_id).execute()

    # Create audit entry in Firestore
    db = firebase_service.db
    db.collection(BILLING_MATRIX_AUDIT_COLLECTION).document().set({
        "version_id": version_id,
        "action": "deleted",
        "timestamp": datetime.now(timezone.utc),
        "user_id": user.get("user_id"),
    })

    return {"message": "Version deleted", "id": version_id}


@router.post("/seed-defaults")
async def seed_defaults(user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    default_plans = [
        {"plan_code": "free", "effective_from": datetime.now(timezone.utc).date(), "version": 1, "rules": {"plan_name": "Plano Free", "billing_cycle": "monthly", "amount": 0.0, "status": "draft"}},
        {"plan_code": "professional", "effective_from": datetime.now(timezone.utc).date(), "version": 1, "rules": {"plan_name": "Plano Professional", "billing_cycle": "monthly", "amount": 197.0, "status": "draft"}},
        {"plan_code": "enterprise", "effective_from": datetime.now(timezone.utc).date(), "version": 1, "rules": {"plan_name": "Plano Enterprise", "billing_cycle": "monthly", "amount": 497.0, "status": "draft"}},
    ]
    created = []
    for plan in default_plans:
        result = supabase.table(BILLING_MATRIX_TABLE).insert(plan).execute()
        if result.data:
            created.append(result.data[0])
    return {"message": f"Seeded {len(created)} plans", "plans": created}
