"""Recurring Expenses Management Module"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, resolve_tenant_id
from app.services.supabase import get_supabase_client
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
    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    query = supabase.table("recurring_expenses").select("*").eq("psychologist_id", tenant_id)
    if active_only:
        query = query.eq("active", True)

    result = query.execute()
    expenses = result.data or []

    return {"expenses": _to_iso_deep(expenses)}


@router.get("/{expense_id}")
async def get_recurring_expense(expense_id: str, user=Depends(get_current_user)):
    """Get specific recurring expense."""
    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    result = supabase.table("recurring_expenses").select("*").eq("id", expense_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Expense not found")

    data = result.data[0]
    if data.get("psychologist_id") != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")

    return {"id": expense_id, **data}


@router.post("")
async def create_recurring_expense(payload: RecurringExpenseCreate, user=Depends(get_current_user)):
    """Create new recurring expense."""
    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    data = payload.model_dump(mode="json")
    data["psychologist_id"] = tenant_id
    data["active"] = True
    data["created_at"] = datetime.now(timezone.utc).isoformat()
    data["created_by"] = user.get("user_id")

    if payload.amount:
        data["amount"] = _normalize_money(payload.amount)
    if payload.start_date:
        coerced = _coerce_datetime(payload.start_date)
        if coerced:
            data["start_date"] = coerced.isoformat()
    if payload.end_date:
        coerced = _coerce_datetime(payload.end_date)
        if coerced:
            data["end_date"] = coerced.isoformat()

    result = supabase.table("recurring_expenses").insert(data).execute()
    created = result.data[0] if result.data else data

    return {"id": created.get("id"), **created}


@router.put("/{expense_id}")
async def update_recurring_expense(expense_id: str, payload: RecurringExpenseUpdate, user=Depends(get_current_user)):
    """Update recurring expense."""
    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    result = supabase.table("recurring_expenses").select("*").eq("id", expense_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Expense not found")

    data = result.data[0]
    if data.get("psychologist_id") != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")

    update_data = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}

    if update_data.get("amount"):
        update_data["amount"] = _normalize_money(update_data["amount"])
    if update_data.get("end_date"):
        coerced = _coerce_datetime(update_data["end_date"])
        if coerced:
            update_data["end_date"] = coerced.isoformat()

    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    supabase.table("recurring_expenses").update(update_data).eq("id", expense_id).execute()

    return {"message": "Expense updated", "id": expense_id}


@router.delete("/{expense_id}")
async def delete_recurring_expense(expense_id: str, user=Depends(get_current_user)):
    """Delete recurring expense (soft delete)."""
    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    result = supabase.table("recurring_expenses").select("*").eq("id", expense_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Expense not found")

    data = result.data[0]
    if data.get("psychologist_id") != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")

    supabase.table("recurring_expenses").update({
        "active": False,
        "deleted_at": datetime.now(timezone.utc).isoformat(),
    }).eq("id", expense_id).execute()

    return {"message": "Expense deleted", "id": expense_id}


@router.get("/estimate/monthly")
async def estimate_monthly_expenses(user=Depends(get_current_user)):
    """Estimate total monthly recurring expenses."""
    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    result = supabase.table("recurring_expenses").select("*").eq("psychologist_id", tenant_id).eq("active", True).execute()
    docs = result.data or []

    total_fixed = 0.0
    total_percentage = 0.0

    for data in docs:
        if data.get("type") == "fixo":
            total_fixed += data.get("amount", 0.0)

    return {
        "estimated_monthly_fixed": total_fixed,
        "estimated_monthly_total": total_fixed,
        "note": "Percentage-based expenses calculated separately",
    }
