"""Recurring Expenses Management Module"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, resolve_tenant_id
from app.services.firebase import firebase_service
from ._shared import _ensure_owner, _to_iso_deep, _coerce_datetime, _normalize_money

router = APIRouter(prefix="/finance/recurring", tags=["finance-recurring"])


class RecurringExpenseCreate(BaseModel):
    type: str = "fixo"
    description: str
    category: Optional[str] = None
    amount: Optional[float] = None
    percentage_base: Optional[str] = None
    recurrence: str = "mensal"
    start_date: str
    end_date: Optional[str] = None
    payment_day: Optional[int] = None
    notes: Optional[str] = None


class RecurringExpenseUpdate(BaseModel):
    description: Optional[str] = None
    category: Optional[str] = None
    amount: Optional[float] = None
    percentage_base: Optional[str] = None
    recurrence: Optional[str] = None
    end_date: Optional[str] = None
    payment_day: Optional[int] = None
    notes: Optional[str] = None
    active: Optional[bool] = None


@router.get("")
async def list_recurring_expenses(active_only: bool = True, user=Depends(get_current_user)):
    """List recurring expenses."""
    db = firebase_service.db
    tenant_id = resolve_tenant_id(user)
    
    query = db.collection("recurring_expenses").where("psychologist_id", "==", tenant_id)
    if active_only:
        query = query.where("active", "==", True)
    
    docs = query.get()
    expenses = []
    for doc in docs:
        data = doc.to_dict()
        expenses.append({"id": doc.id, **data})
    
    return {"expenses": _to_iso_deep(expenses)}


@router.get("/{expense_id}")
async def get_recurring_expense(expense_id: str, user=Depends(get_current_user)):
    """Get specific recurring expense."""
    db = firebase_service.db
    tenant_id = resolve_tenant_id(user)
    
    doc_ref = db.collection("recurring_expenses").document(expense_id)
    doc = doc_ref.get()
    
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Expense not found")
    
    data = doc.to_dict()
    if data.get("psychologist_id") != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return {"id": expense_id, **data}


@router.post("")
async def create_recurring_expense(payload: RecurringExpenseCreate, user=Depends(get_current_user)):
    """Create new recurring expense."""
    db = firebase_service.db
    tenant_id = resolve_tenant_id(user)
    
    data = payload.dict()
    data["psychologist_id"] = tenant_id
    data["active"] = True
    data["created_at"] = datetime.now(timezone.utc)
    data["created_by"] = user.get("user_id")
    
    if payload.amount:
        data["amount"] = _normalize_money(payload.amount)
    if payload.start_date:
        data["start_date"] = _coerce_datetime(payload.start_date)
    if payload.end_date:
        data["end_date"] = _coerce_datetime(payload.end_date)
    
    doc_ref = db.collection("recurring_expenses").document()
    doc_ref.set(data)
    
    return {"id": doc_ref.id, **data}


@router.put("/{expense_id}")
async def update_recurring_expense(expense_id: str, payload: RecurringExpenseUpdate, user=Depends(get_current_user)):
    """Update recurring expense."""
    db = firebase_service.db
    tenant_id = resolve_tenant_id(user)
    
    doc_ref = db.collection("recurring_expenses").document(expense_id)
    doc = doc_ref.get()
    
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Expense not found")
    
    data = doc.to_dict()
    if data.get("psychologist_id") != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    update_data = {k: v for k, v in payload.dict(exclude_unset=True).items() if v is not None}
    
    if update_data.get("amount"):
        update_data["amount"] = _normalize_money(update_data["amount"])
    if update_data.get("end_date"):
        update_data["end_date"] = _coerce_datetime(update_data["end_date"])
    
    update_data["updated_at"] = datetime.now(timezone.utc)
    doc_ref.update(update_data)
    
    return {"message": "Expense updated", "id": expense_id}


@router.delete("/{expense_id}")
async def delete_recurring_expense(expense_id: str, user=Depends(get_current_user)):
    """Delete recurring expense (soft delete)."""
    db = firebase_service.db
    tenant_id = resolve_tenant_id(user)
    
    doc_ref = db.collection("recurring_expenses").document(expense_id)
    doc = doc_ref.get()
    
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Expense not found")
    
    data = doc.to_dict()
    if data.get("psychologist_id") != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    doc_ref.update({"active": False, "deleted_at": datetime.now(timezone.utc)})
    
    return {"message": "Expense deleted", "id": expense_id}


@router.get("/estimate/monthly")
async def estimate_monthly_expenses(user=Depends(get_current_user)):
    """Estimate total monthly recurring expenses."""
    db = firebase_service.db
    tenant_id = resolve_tenant_id(user)
    
    query = db.collection("recurring_expenses").where("psychologist_id", "==", tenant_id).where("active", "==", True)
    docs = query.get()
    
    total_fixed = 0.0
    total_percentage = 0.0
    
    for doc in docs:
        data = doc.to_dict()
        if data.get("type") == "fixo":
            total_fixed += data.get("amount", 0.0)
    
    return {
        "estimated_monthly_fixed": total_fixed,
        "estimated_monthly_total": total_fixed,
        "note": "Percentage-based expenses calculated separately",
    }
