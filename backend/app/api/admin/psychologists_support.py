"""Admin Psychologists Support Module

Endpoints for managing psychologists (listing, support actions, deletion).
Extracted from the monolithic admin.py. Migrated to supabase-py for
psychologists CRUD. auth_phone_identities remains in Firestore.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

from app.services.auth import get_current_user, is_owner
from app.services.supabase import get_supabase_client
from app.services.firebase import firebase_service
from ._shared import (
    _ensure_owner,
    _to_iso,
    _coerce_datetime,
)

router = APIRouter(prefix="/admin", tags=["admin"])


# ============================================================================
# Constants
# ============================================================================

DEFAULT_UI_SETTINGS = {
    "themeMode": "soft-modern",
    "orbStyle": "liquid",
    "orbPosition": "navbar",
    "density": "comfortable",
    "sidebarCollapsed": False,
    "preferredPerspective": "psychologist",
}

ALLOWED_SUBSCRIPTION_STATUS = {"active", "trialing", "past_due", "canceled", "inactive"}


# ============================================================================
# Pydantic Models
# ============================================================================


class SubscriptionStatusUpdate(BaseModel):
    status: str


# ============================================================================
# Local Helpers
# ============================================================================


def _get_psychologist_data(psychologist_id: str) -> Dict[str, Any]:
    supabase = get_supabase_client()
    result = supabase.table("psychologists").select("*").eq("id", psychologist_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Psicologo nao encontrado.")
    return result.data[0]


def _build_psychologist_summary(row: Dict[str, Any]) -> Dict[str, Any]:
    settings = row.get("settings") or {}
    subscription = row.get("subscription") or {}
    subscription_status = (subscription.get("status") or "inactive").lower()
    setup_completed = bool(row.get("setup_completed"))

    requires_support = (not setup_completed) or subscription_status in {"inactive", "past_due", "canceled"}

    return {
        "id": row.get("id"),
        "name": row.get("name") or "Sem nome",
        "email": row.get("email") or "",
        "crp": row.get("crp") or "",
        "setup_completed": setup_completed,
        "ai_model": settings.get("ai_model") or "gpt-4o-mini",
        "subscription_status": subscription_status,
        "subscription_plan": subscription.get("plan_name") or "Plano Professional",
        "updated_at": _to_iso(row.get("updated_at")),
        "created_at": _to_iso(row.get("created_at")),
        "requires_support": requires_support,
    }


# ============================================================================
# API Endpoints
# ============================================================================


@router.get("/psychologists")
async def list_psychologists(
    limit: int = Query(default=200, ge=1, le=500),
    search: Optional[str] = Query(default="", max_length=120),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)

    supabase = get_supabase_client()
    result = supabase.table("psychologists").select("*").execute()
    rows = result.data or []
    search_term = (search or "").strip().lower()

    results: List[Dict[str, Any]] = []
    for row in rows:
        summary = _build_psychologist_summary(row)
        if search_term:
            haystack = f'{summary["id"]} {summary["name"]} {summary["email"]}'.lower()
            if search_term not in haystack:
                continue
        results.append(summary)

    results.sort(key=lambda item: (item.get("updated_at") or item.get("created_at") or ""), reverse=True)
    return results[:limit]


@router.post("/psychologists/{psychologist_id}/support/complete-onboarding")
async def complete_onboarding(
    psychologist_id: str,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    _get_psychologist_data(psychologist_id)

    supabase = get_supabase_client()
    supabase.table("psychologists").update({"setup_completed": True}).eq("id", psychologist_id).execute()
    return {"message": "Onboarding marcado como concluido."}


@router.post("/psychologists/{psychologist_id}/support/reset-ui")
async def reset_ui_settings(
    psychologist_id: str,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    data = _get_psychologist_data(psychologist_id)

    settings = data.get("settings") or {}
    updated_settings = {**settings, "ui": DEFAULT_UI_SETTINGS}

    supabase = get_supabase_client()
    supabase.table("psychologists").update({"settings": updated_settings}).eq("id", psychologist_id).execute()
    return {"message": "Preferencias de interface resetadas."}


@router.post("/psychologists/{psychologist_id}/support/set-subscription")
async def set_subscription_status(
    psychologist_id: str,
    payload: SubscriptionStatusUpdate,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    data = _get_psychologist_data(psychologist_id)

    status = payload.status.strip().lower()
    if status not in ALLOWED_SUBSCRIPTION_STATUS:
        raise HTTPException(status_code=400, detail="Status de assinatura invalido.")

    subscription = data.get("subscription") or {}
    updated_subscription = {**subscription, "status": status}
    if status == "active" and not updated_subscription.get("started_at"):
        updated_subscription["started_at"] = datetime.utcnow().isoformat()

    supabase = get_supabase_client()
    supabase.table("psychologists").update({"subscription": updated_subscription}).eq("id", psychologist_id).execute()
    return {"message": f"Assinatura atualizada para '{status}'."}


@router.post("/psychologists/{psychologist_id}/support/grant-access")
async def grant_full_access(
    psychologist_id: str,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    data = _get_psychologist_data(psychologist_id)

    subscription = data.get("subscription") or {}
    updated_subscription = {**subscription, "status": "active"}
    if not updated_subscription.get("started_at"):
        updated_subscription["started_at"] = datetime.utcnow().isoformat()

    supabase = get_supabase_client()
    supabase.table("psychologists").update({
        "setup_completed": True,
        "subscription": updated_subscription,
    }).eq("id", psychologist_id).execute()
    return {"message": "Acesso liberado (onboarding + assinatura ativa)."}


@router.delete("/psychologists/{psychologist_id}")
async def delete_psychologist_account(
    psychologist_id: str,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    _get_psychologist_data(psychologist_id)

    # Remove the main psychologist profile from Supabase
    supabase = get_supabase_client()
    supabase.table("psychologists").delete().eq("id", psychologist_id).execute()

    # Remove related phone identity bindings (Firestore only — no Supabase table)
    db = firebase_service.db
    identity_docs = list(
        db.collection("auth_phone_identities").where("uid", "==", psychologist_id).stream()
    )
    for doc in identity_docs:
        db.collection("auth_phone_identities").document(doc.id).delete()

    # Try to remove Firebase Auth account (if it exists).
    auth_account_removed = False
    try:
        from firebase_admin import auth as firebase_auth
        firebase_auth.delete_user(psychologist_id)
        auth_account_removed = True
    except Exception:
        auth_account_removed = False

    return {
        "message": "Conta do psicologo removida com sucesso.",
        "auth_account_removed": auth_account_removed,
        "phone_identities_removed": len(identity_docs),
    }
