"""Finance Accountant Views Module"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_accountant, resolve_tenant_id
from app.services.supabase import get_supabase_client
from ._shared import _ensure_owner, _to_iso_deep, _coerce_datetime, _normalize_money

router = APIRouter(prefix="/finance/accountant", tags=["finance-accountant"])


@router.get("/clients")
async def list_accountant_clients(user=Depends(get_current_user)):
    """List clients for accountant."""
    supabase = get_supabase_client()
    claims = user.get("claims", {})
    psychologist_ids = claims.get("psychologist_ids", [])

    if not psychologist_ids:
        return {"clients": []}

    clients = []
    for pid in psychologist_ids:
        result = supabase.table("psychologists").select("id, name, email").eq("id", pid).execute()
        if result.data:
            data = result.data[0]
            clients.append({"id": pid, "name": data.get("name"), "email": data.get("email")})

    return {"clients": clients}


@router.get("/summary")
async def get_accountant_summary(user=Depends(get_current_user)):
    """Get summary for accountant."""
    supabase = get_supabase_client()
    claims = user.get("claims", {})
    psychologist_ids = claims.get("psychologist_ids", [])

    total_revenue = 0.0
    total_expenses = 0.0
    client_count = len(psychologist_ids)

    for pid in psychologist_ids:
        result = supabase.table("financial_records").select("type, amount").eq("psychologist_id", pid).execute()
        for data in (result.data or []):
            amount = data.get("amount", 0.0)
            if data.get("type") == "receita":
                total_revenue += amount
            else:
                total_expenses += amount

    return {
        "client_count": client_count,
        "total_revenue": total_revenue,
        "total_expenses": total_expenses,
        "profit": total_revenue - total_expenses,
    }


@router.get("/reports")
async def get_accountant_reports(period: str = "monthly", user=Depends(get_current_user)):
    """Get accountant reports."""
    supabase = get_supabase_client()
    claims = user.get("claims", {})
    psychologist_ids = claims.get("psychologist_ids", [])

    reports = []
    for pid in psychologist_ids:
        psy_result = supabase.table("psychologists").select("id, name").eq("id", pid).execute()
        if not psy_result.data:
            continue

        pdata = psy_result.data[0]

        # Get financial records
        fin_result = supabase.table("financial_records").select("type, amount").eq("psychologist_id", pid).execute()
        revenue = 0.0
        expenses = 0.0

        for data in (fin_result.data or []):
            amount = data.get("amount", 0.0)
            if data.get("type") == "receita":
                revenue += amount
            else:
                expenses += amount

        reports.append({
            "psychologist_id": pid,
            "name": pdata.get("name"),
            "revenue": revenue,
            "expenses": expenses,
            "profit": revenue - expenses,
        })

    return {"reports": reports}
