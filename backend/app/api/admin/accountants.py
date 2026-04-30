"""Admin Accountants Management Module

Endpoints for managing accountant assignments, claims, and leads.
"""
from fastapi import APIRouter, Body, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

from app.services.auth import get_current_user, is_owner
from app.services.firebase import firebase_service
from ._shared import (
    _ensure_owner,
    _to_iso_deep,
    _coerce_datetime,
    _resolve_auth_user,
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
    """List all accountants."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    accountants = []
    query = db.collection("accountants").limit(limit).get()
    
    for doc in query:
        accountants.append({"id": doc.id, **doc.to_dict()})
    
    return {"accountants": _to_iso_deep(accountants)}


@router.get("/leads")
async def list_accountant_leads(
    limit: int = Query(50, ge=1, le=500),
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """List accountant leads."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    leads = []
    query = (
        db.collection("accountant_leads")
        .order_by("created_at", direction="DESCENDING")
        .limit(limit)
        .get()
    )
    
    for doc in query:
        leads.append({"id": doc.id, **doc.to_dict()})
    
    return {"leads": _to_iso_deep(leads)}


@router.get("/assignments")
async def list_accountant_assignments(
    status: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """List accountant assignments."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    assignments = []
    
    query = db.collection("accountant_assignments").limit(limit)
    if status:
        query = query.where("status", "==", status)
    
    for doc in query.get():
        assignments.append({"id": doc.id, **doc.to_dict()})
    
    return {"assignments": _to_iso_deep(assignments)}


@router.post("/claims/upsert")
async def upsert_accountant_claims(
    payload: AccountantClaimsUpsertPayload,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Upsert accountant claims."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    
    # Get current claims
    claims_ref = db.collection("_auth_claims").document(payload.uid)
    claims_doc = claims_ref.get()
    
    if claims_doc.exists:
        current_claims = claims_doc.to_dict()
        current_psychologist_ids = await _get_claim_psychologist_ids(db, current_claims)
        
        # Merge psychologist IDs
        merged_ids = list(set(current_psychologist_ids + payload.psychologist_ids))
        updated_claims = _build_accountant_claims(current_claims, merged_ids)
        claims_ref.set(updated_claims, merge=True)
        
        return {"claims": _to_iso_deep(updated_claims)}
    else:
        # Create new claims
        new_claims = _build_accountant_claims({
            "uid": payload.uid,
            "email": payload.email,
            "display_name": payload.display_name,
        }, payload.psychologist_ids)
        claims_ref.set(new_claims)
        
        return {"claims": _to_iso_deep(new_claims)}


@router.post("/assign")
async def assign_accountant_to_psychologist(
    payload: AccountantAssignmentPayload,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Assign accountant to psychologist."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    
    # Verify psychologist exists
    psychologist_doc = db.collection("psychologists").document(payload.psychologist_id).get()
    if not psychologist_doc.exists:
        raise HTTPException(status_code=404, detail="Psychologist not found")
    
    # Check existing assignment
    existing_query = (
        db.collection("accountant_assignments")
        .where("psychologist_id", "==", payload.psychologist_id)
        .where("status", "==", "active")
        .limit(1)
        .get()
    )
    
    if existing_query:
        raise HTTPException(
            status_code=409,
            detail="Psychologist already has an active accountant assignment"
        )
    
    # Create assignment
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
        "created_at": _coerce_datetime(None),
    }
    
    doc_ref = db.collection("accountant_assignments").document()
    doc_ref.set(assignment_data)
    
    # Update psychologist subscription
    psychologist_ref = db.collection("psychologists").document(payload.psychologist_id)
    psychologist_ref.update({
        "subscription.accountant_uid": payload.accountant_uid,
        "subscription.accountant_email": payload.accountant_email,
    })
    
    return {"assignment": {"id": doc_ref.id, **assignment_data}}


@router.delete("/assignments/{psychologist_id}")
async def remove_accountant_assignment(
    psychologist_id: str,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Remove accountant assignment."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    
    # Find active assignment
    existing_query = (
        db.collection("accountant_assignments")
        .where("psychologist_id", "==", psychologist_id)
        .where("status", "==", "active")
        .limit(1)
        .get()
    )
    
    if not existing_query:
        raise HTTPException(status_code=404, detail="No active assignment found")
    
    assignment_doc = existing_query[0]
    
    # Update assignment status
    db.collection("accountant_assignments").document(assignment_doc.id).update({
        "status": "inactive",
        "ended_at": _coerce_datetime(None),
    })
    
    # Remove from psychologist
    db.collection("psychologists").document(psychologist_id).update({
        "subscription.accountant_uid": None,
        "subscription.accountant_email": None,
    })
    
    return {"message": "Assignment removed successfully"}


@router.patch("/assignments/{psychologist_id}")
async def update_accountant_assignment(
    psychologist_id: str,
    payload: AccountantAssignmentUpdatePayload,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Update accountant assignment."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    
    # Find active assignment
    existing_query = (
        db.collection("accountant_assignments")
        .where("psychologist_id", "==", psychologist_id)
        .where("status", "==", "active")
        .limit(1)
        .get()
    )
    
    if not existing_query:
        raise HTTPException(status_code=404, detail="No active assignment found")
    
    assignment_doc = existing_query[0]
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
    
    db.collection("accountant_assignments").document(assignment_doc.id).update(update_data)
    
    return {"message": "Assignment updated successfully"}
