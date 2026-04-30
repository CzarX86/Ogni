"""Finance Records Management Module

Endpoints for managing financial records (revenue and expenses).
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner, resolve_tenant_id
from app.services.firebase import firebase_service
from app.models.finance import FinancialRecordType
from ._shared import _ensure_owner, _to_iso_deep, _coerce_datetime, _coerce_float, _normalize_money

router = APIRouter(prefix="/finance/records", tags=["finance-records"])


class FinancialRecordCreate(BaseModel):
    type: str = "receita"
    amount: float
    description: str
    category: Optional[str] = None
    patient_id: Optional[str] = None
    appointment_id: Optional[str] = None
    date: Optional[str] = None
    payment_method: Optional[str] = None
    notes: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


class FinancialRecordUpdate(BaseModel):
    amount: Optional[float] = None
    description: Optional[str] = None
    category: Optional[str] = None
    payment_method: Optional[str] = None
    payment_status: Optional[str] = None
    paid_at: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None


@router.get("")
async def list_records(
    type: Optional[str] = None,
    patient_id: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
    user=Depends(get_current_user),
):
    """List financial records with filtering."""
    db = firebase_service.db
    tenant_id = resolve_tenant_id(user)
    
    query = db.collection("financial_records").where("psychologist_id", "==", tenant_id).limit(limit)
    
    if type:
        query = query.where("type", "==", type)
    if patient_id:
        query = query.where("patient_id", "==", patient_id)
    
    docs = query.get()
    records = []
    for doc in docs:
        data = doc.to_dict()
        records.append({"id": doc.id, **data})
    
    return {"records": _to_iso_deep(records)}


@router.get("/{record_id}")
async def get_record(record_id: str, user=Depends(get_current_user)):
    """Get specific financial record."""
    db = firebase_service.db
    tenant_id = resolve_tenant_id(user)
    
    doc_ref = db.collection("financial_records").document(record_id)
    doc = doc_ref.get()
    
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Record not found")
    
    data = doc.to_dict()
    if data.get("psychologist_id") != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return {"id": record_id, **data}


@router.post("")
async def create_record(payload: FinancialRecordCreate, user=Depends(get_current_user)):
    """Create new financial record."""
    db = firebase_service.db
    tenant_id = resolve_tenant_id(user)
    
    data = payload.dict()
    data["psychologist_id"] = tenant_id
    data["type"] = payload.type or "receita"
    data["amount"] = _normalize_money(payload.amount)
    data["payment_status"] = "pending"
    data["created_at"] = datetime.now(timezone.utc)
    data["created_by"] = user.get("user_id")
    
    if payload.date:
        data["date"] = _coerce_datetime(payload.date)
    else:
        data["date"] = datetime.now(timezone.utc)
    
    doc_ref = db.collection("financial_records").document()
    doc_ref.set(data)
    
    return {"id": doc_ref.id, **data}


@router.put("/{record_id}")
async def update_record(record_id: str, payload: FinancialRecordUpdate, user=Depends(get_current_user)):
    """Update financial record."""
    db = firebase_service.db
    tenant_id = resolve_tenant_id(user)
    
    doc_ref = db.collection("financial_records").document(record_id)
    doc = doc_ref.get()
    
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Record not found")
    
    data = doc.to_dict()
    if data.get("psychologist_id") != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    update_data = {k: v for k, v in payload.dict(exclude_unset=True).items() if v is not None}
    
    if update_data.get("amount"):
        update_data["amount"] = _normalize_money(update_data["amount"])
    if update_data.get("paid_at"):
        update_data["paid_at"] = _coerce_datetime(update_data["paid_at"])
    
    update_data["updated_at"] = datetime.now(timezone.utc)
    doc_ref.update(update_data)
    
    return {"message": "Record updated", "id": record_id}


@router.delete("/{record_id}")
async def delete_record(record_id: str, user=Depends(get_current_user)):
    """Delete financial record."""
    db = firebase_service.db
    tenant_id = resolve_tenant_id(user)
    
    doc_ref = db.collection("financial_records").document(record_id)
    doc = doc_ref.get()
    
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Record not found")
    
    data = doc.to_dict()
    if data.get("psychologist_id") != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    doc_ref.delete()
    
    return {"message": "Record deleted", "id": record_id}


@router.get("/summary/total")
async def get_financial_summary(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user=Depends(get_current_user),
):
    """Get financial summary totals."""
    db = firebase_service.db
    tenant_id = resolve_tenant_id(user)
    
    query = db.collection("financial_records").where("psychologist_id", "==", tenant_id)
    docs = query.get()
    
    total_revenue = 0.0
    total_expense = 0.0
    total_pending = 0.0
    
    for doc in docs:
        data = doc.to_dict()
        amount = data.get("amount", 0.0)
        if data.get("type") == "receita":
            total_revenue += amount
            if data.get("payment_status") == "pending":
                total_pending += amount
        else:
            total_expense += amount
    
    return {
        "total_revenue": total_revenue,
        "total_expense": total_expense,
        "profit": total_revenue - total_expense,
        "pending_receivables": total_pending,
    }
