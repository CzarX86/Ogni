"""Admin Accountants Management Module

Endpoints for managing accountant assignments, claims, and leads.
Fully migrated from Firebase to supabase-py.
"""
from fastapi import APIRouter, Body, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

from app.services.auth import get_current_user, is_owner
from app.services.supabase import get_supabase_client
from ._shared import (
    _ensure_owner,
    _to_iso_deep,
    _coerce_datetime,
    _get_claim_psychologist_ids,
    _build_accountant_claims,
    _remove_psychologist_from_claims,
    _upsert_accountant_profile_from_auth,
    _latest_accountant_lead_by_email,
    _normalize_assignment_status,
    _normalize_additional_services,
    _normalize_money,
    _normalize_string_list,
)

router = APIRouter(prefix="/admin/accountants", tags=["admin-accountants"])

ACCOUNTANT_PROFILES_TABLE = "accountant_profiles"
ACCOUNTANT_LEADS_TABLE = "accountant_leads"


# ============================================================================
# Pydantic Models
# ============================================================================

class AccountantClaimsUpsertPayload(BaseModel):
    """Upsert accountant claims with psychologist IDs."""
    uid: str
    email: str
    display_name: Optional[str] = None
    psychologist_ids: List[str] = Field(default_factory=list)
    mode: str = "upsert"


class AccountantAssignmentPayload(BaseModel):
    """Assign accountant to psychologist with billing details."""
    psychologist_id: str
    accountant_uid: str
    accountant_email: str
    billing_model: str = "standard"
    billing_cycle: str = "monthly"
    amount: float = 0.0
    currency: str = "BRL"
    payment_mode: str = "mock"
    additional_services: List[Dict] = Field(default_factory=list)
    notes: Optional[str] = None


class AccountantAssignmentUpdatePayload(BaseModel):
    """Update existing accountant assignment."""
    billing_model: Optional[str] = None
    billing_cycle: Optional[str] = None
    amount: Optional[float] = None
    currency: Optional[str] = None
    payment_mode: Optional[str] = None
    additional_services: Optional[List[Dict]] = None
    status: Optional[str] = None
    notes: Optional[str] = None


# ============================================================================
# API Endpoints
# ============================================================================


@router.get("")
async def list_accountants(
    limit: int = Query(50, ge=1, le=500),
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    result = supabase.table(ACCOUNTANT_PROFILES_TABLE).select("*").limit(limit).execute()
    accountants = result.data or []
    return {"accountants": _to_iso_deep(accountants)}


@router.get("/leads")
async def list_accountant_leads(
    limit: int = Query(50, ge=1, le=500),
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    result = (
        supabase.table(ACCOUNTANT_LEADS_TABLE)
        .select("*")
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    leads = result.data or []
    return {"leads": _to_iso_deep(leads)}


@router.get("/assignments")
async def list_accountant_assignments(
    status: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    query = supabase.table("accountant_assignments").select("*").limit(limit)
    if status:
        query = query.eq("status", status)
    result = query.execute()
    return {"assignments": _to_iso_deep(result.data or [])}


@router.post("/claims/upsert")
async def upsert_accountant_claims(
    payload: AccountantClaimsUpsertPayload,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    supabase = get_supabase_client()

    # Check existing profile
    existing = supabase.table("accountant_profiles").select("*").eq("uid", payload.uid).execute()
    if existing.data:
        profile = existing.data[0]
        current_psychologist_ids = profile.get("psychologist_ids") or []
        merged_ids = list(set(list(current_psychologist_ids) + payload.psychologist_ids))
        supabase.table("accountant_profiles").update({
            "psychologist_ids": merged_ids,
        }).eq("uid", payload.uid).execute()
        updated_claims = _build_accountant_claims(profile, merged_ids)
        return {"claims": _to_iso_deep(updated_claims)}
    else:
        new_profile = {
            "uid": payload.uid,
            "email": payload.email,
            "display_name": payload.display_name,
            "psychologist_ids": payload.psychologist_ids,
            "roles": [],
        }
        result = supabase.table("accountant_profiles").insert(new_profile).execute()
        new_claims = _build_accountant_claims(new_profile, payload.psychologist_ids)
        return {"claims": _to_iso_deep(new_claims)}


@router.post("/assign")
async def assign_accountant_to_psychologist(
    payload: AccountantAssignmentPayload,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)

    # Verify psychologist exists via Supabase
    supabase = get_supabase_client()
    psychologist = supabase.table("psychologists").select("id").eq("id", payload.psychologist_id).execute()
    if not psychologist.data:
        raise HTTPException(status_code=404, detail="Psychologist not found")

    # Check existing assignment via Supabase
    existing = supabase.table("accountant_assignments").select("id").eq("psychologist_id", payload.psychologist_id).eq("status", "active").execute()
    if existing.data:
        raise HTTPException(
            status_code=409,
            detail="Psychologist already has an active accountant assignment"
        )

    assignment_data = {
        "psychologist_id": payload.psychologist_id,
        "accountant_uid": payload.accountant_uid,
        "accountant_email": payload.accountant_email,
        "billing_model": payload.billing_model,
        "billing_cycle": payload.billing_cycle,
        "amount": payload.amount,
        "currency": payload.currency,
        "payment_mode": payload.payment_mode,
        "additional_services": _normalize_additional_services(payload.additional_services),
        "status": "active",
        "notes": payload.notes,
    }
    result = supabase.table("accountant_assignments").insert(assignment_data).execute()

    # Update psychologist subscription in Supabase
    supabase.table("psychologists").update({
        "subscription": {
            "accountant_uid": payload.accountant_uid,
            "accountant_email": payload.accountant_email,
        }
    }).eq("id", payload.psychologist_id).execute()

    created = result.data[0] if result.data else assignment_data
    return {"assignment": {"id": created.get("id"), **assignment_data}}


@router.delete("/assignments/{psychologist_id}")
async def remove_accountant_assignment(
    psychologist_id: str,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    existing = supabase.table("accountant_assignments").select("id").eq("psychologist_id", psychologist_id).eq("status", "active").execute()
    if not existing.data:
        raise HTTPException(status_code=404, detail="No active assignment found")

    supabase.table("accountant_assignments").update({
        "status": "inactive",
        "ended_at": _coerce_datetime(None),
    }).eq("psychologist_id", psychologist_id).eq("status", "active").execute()

    supabase.table("psychologists").update({
        "subscription": {
            "accountant_uid": None,
            "accountant_email": None,
        }
    }).eq("id", psychologist_id).execute()

    return {"message": "Assignment removed successfully"}


@router.patch("/assignments/{psychologist_id}")
async def update_accountant_assignment(
    psychologist_id: str,
    payload: AccountantAssignmentUpdatePayload,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    existing = supabase.table("accountant_assignments").select("id").eq("psychologist_id", psychologist_id).eq("status", "active").execute()
    if not existing.data:
        raise HTTPException(status_code=404, detail="No active assignment found")

    update_data = {}
    if payload.billing_model is not None:
        update_data["billing_model"] = payload.billing_model
    if payload.billing_cycle is not None:
        update_data["billing_cycle"] = payload.billing_cycle
    if payload.amount is not None:
        update_data["amount"] = _normalize_money(payload.amount)
    if payload.currency is not None:
        update_data["currency"] = payload.currency
    if payload.payment_mode is not None:
        update_data["payment_mode"] = payload.payment_mode
    if payload.additional_services is not None:
        update_data["additional_services"] = _normalize_additional_services(payload.additional_services)
    if payload.status is not None:
        update_data["status"] = _normalize_assignment_status(payload.status)
    if payload.notes is not None:
        update_data["notes"] = payload.notes

    supabase.table("accountant_assignments").update(update_data).eq("psychologist_id", psychologist_id).eq("status", "active").execute()
    return {"message": "Assignment updated successfully"}
