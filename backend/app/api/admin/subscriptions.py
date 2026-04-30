"""Admin Subscriptions Management Module

Endpoints for managing psychologist subscriptions and support operations.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner
from app.services.firebase import firebase_service
from app.services.billing_catalog import get_billing_catalog, resolve_plan_pricing
from app.services.feature_access import FEATURE_GRANTS_COLLECTION
from ._shared import (
    _ensure_owner,
    _to_iso_deep,
    _coerce_datetime,
    _coerce_float,
    _get_psychologist_data,
    _build_psychologist_summary,
    _monthly_subscription_amount,
)

router = APIRouter(prefix="/admin", tags=["admin-subscriptions"])


# ============================================================================
# Pydantic Models
# ============================================================================

class SubscriptionStatusUpdate(BaseModel):
    """Update subscription status."""
    status: str
    plan_name: Optional[str] = None
    amount: Optional[float] = None
    next_billing_date: Optional[str] = None


class FeatureGrantPayload(BaseModel):
    """Grant feature access payload."""
    feature: str
    granted: bool = True
    expires_at: Optional[str] = None
    notes: Optional[str] = None


class SupportResetUIPayload(BaseModel):
    """Reset UI settings payload."""
    reset_sidebar: bool = True
    reset_theme: bool = False
    reset_orb: bool = False


# ============================================================================
# API Endpoints - Overview & Insights
# ============================================================================

@router.get("/overview")
async def get_admin_overview(
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Get admin overview dashboard."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    
    # Count psychologists
    psychologists_count = len(db.collection("psychologists").get())
    
    # Count active subscriptions
    active_count = 0
    psychologists = db.collection("psychologists").get()
    for doc in psychologists:
        data = doc.to_dict()
        if data.get("subscription", {}).get("status") == "active":
            active_count += 1
    
    # Count accountant assignments
    assignments_count = len(db.collection("accountant_assignments")
        .where("status", "==", "active")
        .get())
    
    return {
        "psychologists_count": psychologists_count,
        "active_subscriptions": active_count,
        "accountant_assignments": assignments_count,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/ai/insights")
async def get_ai_insights(
    days: int = Query(30, ge=1, le=90),
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Get AI usage insights."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    from datetime import timedelta
    
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    
    # Get AI usage logs
    usage_logs = []
    query = (
        db.collection("ai_usage_logs")
        .where("timestamp", ">=", cutoff)
        .order_by("timestamp", direction="DESCENDING")
        .limit(1000)
        .get()
    )
    
    total_tokens = 0
    total_cost = 0.0
    model_counts = {}
    
    for doc in query:
        data = doc.to_dict()
        total_tokens += data.get("total_tokens", 0)
        total_cost += data.get("estimated_cost_usd", 0.0)
        model = data.get("model", "unknown")
        model_counts[model] = model_counts.get(model, 0) + 1
    
    return {
        "period_days": days,
        "total_tokens": total_tokens,
        "total_cost_usd": total_cost,
        "total_requests": len(usage_logs),
        "model_breakdown": model_counts,
    }


@router.get("/finance/dashboard")
async def get_finance_dashboard(
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Get finance dashboard data."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    
    # Get monthly revenue
    revenue = 0.0
    financial_records = db.collection("financial_records").get()
    for doc in financial_records:
        data = doc.to_dict()
        if data.get("type") == "receita":
            revenue += data.get("amount", 0.0)
    
    # Get expenses
    expenses = 0.0
    for doc in financial_records:
        data = doc.to_dict()
        if data.get("type") == "despesa":
            expenses += data.get("amount", 0.0)
    
    return {
        "monthly_revenue": revenue,
        "monthly_expenses": expenses,
        "profit": revenue - expenses,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ============================================================================
# API Endpoints - Psychologists Management
# ============================================================================

@router.get("/psychologists")
async def list_psychologists(
    status: Optional[str] = None,
    subscription_status: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
    cursor: Optional[str] = None,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """List psychologists with filtering and pagination."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    psychologists = []
    
    query = db.collection("psychologists").limit(limit)
    
    # Apply filters
    if status:
        query = query.where("setup_completed", "==", status == "completed")
    if subscription_status:
        query = query.where("subscription.status", "==", subscription_status)
    
    # Apply cursor pagination
    if cursor:
        from ._shared import _decode_cursor
        cursor_data = _decode_cursor(cursor)
        if cursor_data and "created_at" in cursor_data:
            query = query.order_by("created_at", direction="ASCENDING")
            query = query.start_after([cursor_data["created_at"]])
    
    docs = query.get()
    
    for doc in docs:
        psychologists.append(_build_psychologist_summary({"id": doc.id, **doc.to_dict()}))
    
    # Build next cursor
    next_cursor = None
    if len(psychologists) == limit and psychologists:
        from ._shared import _build_next_cursor
        next_cursor = _build_next_cursor(
            {"created_at": docs[-1].to_dict().get("created_at")},
            ["created_at"]
        )
    
    return {
        "psychologists": _to_iso_deep(psychologists),
        "next_cursor": next_cursor,
        "has_more": next_cursor is not None,
    }


@router.post("/psychologists/{psychologist_id}/support/complete-onboarding")
async def complete_onboarding(
    psychologist_id: str,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Mark psychologist onboarding as complete."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    psychologist_ref = db.collection("psychologists").document(psychologist_id)
    
    doc = psychologist_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Psychologist not found")
    
    psychologist_ref.update({
        "setup_completed": True,
        "onboarding_completed_at": datetime.now(timezone.utc),
    })
    
    return {"message": "Onboarding completed", "psychologist_id": psychologist_id}


@router.post("/psychologists/{psychologist_id}/support/reset-ui")
async def reset_ui_settings(
    psychologist_id: str,
    payload: SupportResetUIPayload,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Reset psychologist UI settings."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    psychologist_ref = db.collection("psychologists").document(psychologist_id)
    
    doc = psychologist_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Psychologist not found")
    
    update_data = {}
    
    if payload.reset_sidebar:
        update_data["settings.ui.sidebarCollapsed"] = False
    if payload.reset_theme:
        update_data["settings.ui.themeMode"] = "soft-modern"
    if payload.reset_orb:
        update_data["settings.ui.orbStyle"] = "liquid"
        update_data["settings.ui.orbPosition"] = "navbar"
    
    psychologist_ref.update(update_data)
    
    return {"message": "UI settings reset", "updated": list(update_data.keys())}


@router.post("/psychologists/{psychologist_id}/support/set-subscription")
async def set_subscription(
    psychologist_id: str,
    payload: SubscriptionStatusUpdate,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Set psychologist subscription status."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    psychologist_ref = db.collection("psychologists").document(psychologist_id)
    
    doc = psychologist_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Psychologist not found")
    
    update_data = {
        "subscription.status": payload.status,
    }
    
    if payload.plan_name:
        update_data["subscription.plan_name"] = payload.plan_name
    if payload.amount is not None:
        update_data["subscription.amount"] = _coerce_float(payload.amount)
    if payload.next_billing_date:
        update_data["subscription.next_billing_date"] = payload.next_billing_date
    
    psychologist_ref.update(update_data)
    
    return {"message": "Subscription updated", "subscription": update_data}


@router.post("/psychologists/{psychologist_id}/support/grant-access")
async def grant_feature_access(
    psychologist_id: str,
    payload: FeatureGrantPayload,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Grant feature access to psychologist."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    
    grant_data = {
        "tenant_id": psychologist_id,
        "feature": payload.feature,
        "granted": payload.granted,
        "granted_at": datetime.now(timezone.utc),
        "notes": payload.notes,
    }
    
    if payload.expires_at:
        grant_data["expires_at"] = _coerce_datetime(payload.expires_at)
    
    doc_ref = db.collection(FEATURE_GRANTS_COLLECTION).document()
    doc_ref.set(grant_data)
    
    return {"message": "Feature access granted", "grant_id": doc_ref.id}


@router.delete("/psychologists/{psychologist_id}")
async def delete_psychologist(
    psychologist_id: str,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Delete psychologist (admin operation)."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    psychologist_ref = db.collection("psychologists").document(psychologist_id)
    
    doc = psychologist_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Psychologist not found")
    
    # Soft delete - mark as inactive
    psychologist_ref.update({
        "active": False,
        "deleted_at": datetime.now(timezone.utc),
        "deleted_by": user.get("user_id"),
    })
    
    return {"message": "Psychologist marked as deleted", "psychologist_id": psychologist_id}
