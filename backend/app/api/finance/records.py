"""Finance Records Management Module

Endpoints for managing financial records (revenue and expenses).
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner, resolve_tenant_id
from app.services.supabase import get_supabase_client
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
    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    query = supabase.table("financial_records").select("*").eq("psychologist_id", tenant_id).limit(limit)

    if type:
        query = query.eq("type", type)
    if patient_id:
        query = query.eq("patient_id", patient_id)

    result = query.execute()
    records = [{"id": r.get("id"), **r} for r in (result.data or [])]

    return {"records": _to_iso_deep(records)}


@router.get("/{record_id}")
async def get_record(record_id: str, user=Depends(get_current_user)):
    """Get specific financial record."""
    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    result = supabase.table("financial_records").select("*").eq("id", record_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Record not found")

    data = result.data[0]
    if data.get("psychologist_id") != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")

    return {"id": record_id, **data}


@router.post("")
async def create_record(payload: FinancialRecordCreate, user=Depends(get_current_user)):
    """Create new financial record."""
    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    insert_data = {
        "psychologist_id": tenant_id,
        "type": payload.type or "receita",
        "value": _normalize_money(payload.amount),
        "description": payload.description,
        "status": "pending",
        "patient_id": payload.patient_id,
        "payment_method": payload.payment_method,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    if payload.date:
        coerced = _coerce_datetime(payload.date)
        insert_data["due_date"] = coerced.isoformat() if coerced else payload.date
    else:
        insert_data["due_date"] = datetime.now(timezone.utc).isoformat()

    result = supabase.table("financial_records").insert(insert_data).execute()
    created = result.data[0] if result.data else insert_data

    return {"id": created.get("id"), **created}


@router.put("/{record_id}")
async def update_record(record_id: str, payload: FinancialRecordUpdate, user=Depends(get_current_user)):
    """Update financial record."""
    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    result = supabase.table("financial_records").select("*").eq("id", record_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Record not found")

    data = result.data[0]
    if data.get("psychologist_id") != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")

    update_data = {}
    for k, v in payload.model_dump(exclude_unset=True).items():
        if v is None:
            continue
        if k == "amount":
            update_data["value"] = _normalize_money(v)
        elif k == "payment_status":
            update_data["status"] = v
        elif k == "paid_at":
            coerced = _coerce_datetime(v)
            if coerced:
                update_data["paid_date"] = coerced.isoformat()
        elif k == "date":
            coerced = _coerce_datetime(v)
            if coerced:
                update_data["due_date"] = coerced.isoformat()
        elif k in ("description", "payment_method", "patient_id", "type"):
            update_data[k] = v
        else:
            update_data[k] = v

    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    supabase.table("financial_records").update(update_data).eq("id", record_id).execute()

    return {"message": "Record updated", "id": record_id}


@router.delete("/{record_id}")
async def delete_record(record_id: str, user=Depends(get_current_user)):
    """Delete financial record."""
    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    result = supabase.table("financial_records").select("*").eq("id", record_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Record not found")

    data = result.data[0]
    if data.get("psychologist_id") != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied")

    supabase.table("financial_records").delete().eq("id", record_id).execute()

    return {"message": "Record deleted", "id": record_id}


@router.get("/summary/total")
async def get_financial_summary(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user=Depends(get_current_user),
):
    """Get financial summary totals."""
    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    result = supabase.table("financial_records").select("type, value, status").eq("psychologist_id", tenant_id).execute()
    docs = result.data or []

    total_revenue = 0.0
    total_expense = 0.0
    total_pending = 0.0

    for data in docs:
        amount = float(data.get("value", 0) or 0)
        if data.get("type") == "receita":
            total_revenue += amount
            if data.get("status") == "pending":
                total_pending += amount
        else:
            total_expense += amount

    return {
        "total_revenue": total_revenue,
        "total_expense": total_expense,
        "profit": total_revenue - total_expense,
        "pending_receivables": total_pending,
    }
