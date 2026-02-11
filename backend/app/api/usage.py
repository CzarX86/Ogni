from fastapi import APIRouter, Depends, HTTPException
from app.services.firebase import firebase_service
from app.services.auth import get_psychologist_id
from app.models.schemas import AIUsageLog
from typing import List, Optional
from datetime import datetime

router = APIRouter(prefix="/usage", tags=["usage"])

@router.get("/summary")
async def get_usage_summary_me(psychologist_id: str = Depends(get_psychologist_id)):
    filters = [("tenant_id", "==", psychologist_id)]
    logs = firebase_service.list("ai_usage_logs", AIUsageLog, filters=filters)
    # Only logs created by the current user
    logs = [log for log in logs if log.user_id == psychologist_id]
    
    total_tokens = sum(log.total_tokens for log in logs)
    total_cost_usd = sum(log.estimated_cost_usd for log in logs)
    total_cost_brl = sum(log.estimated_cost_brl for log in logs)
    
    return {
        "tenant_id": psychologist_id,
        "total_tokens": total_tokens,
        "total_cost_usd": total_cost_usd,
        "total_cost_brl": total_cost_brl,
        "interaction_count": len(logs)
    }

@router.get("/logs", response_model=List[AIUsageLog])
async def get_usage_logs_me(psychologist_id: str = Depends(get_psychologist_id)):
    filters = [("tenant_id", "==", psychologist_id)]
    logs = firebase_service.list("ai_usage_logs", AIUsageLog, filters=filters)
    return [log for log in logs if log.user_id == psychologist_id]

@router.get("/statement")
async def get_usage_statement(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    call_type: Optional[str] = None,
    limit: int = 200,
    psychologist_id: str = Depends(get_psychologist_id)
):
    filters = [("tenant_id", "==", psychologist_id)]
    if call_type:
        filters.append(("call_type", "==", call_type))
    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date)
            if len(start_date) == 10:
                start_dt = start_dt.replace(hour=0, minute=0, second=0, microsecond=0)
            filters.append(("timestamp", ">=", start_dt))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_date format. Use ISO.")
    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date)
            if len(end_date) == 10:
                end_dt = end_dt.replace(hour=23, minute=59, second=59, microsecond=999999)
            filters.append(("timestamp", "<=", end_dt))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end_date format. Use ISO.")

    logs = firebase_service.list("ai_usage_logs", AIUsageLog, filters=filters, limit=limit)
    logs = [log for log in logs if log.user_id == psychologist_id]

    # Sort newest first
    logs.sort(key=lambda x: x.timestamp, reverse=True)

    return {
        "items": [log.model_dump() for log in logs],
        "count": len(logs)
    }

@router.get("/{tenant_id}", response_model=List[AIUsageLog])
async def get_tenant_usage(tenant_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    if tenant_id != psychologist_id:
        raise HTTPException(status_code=403, detail="Acesso negado.")
    filters = [("tenant_id", "==", psychologist_id)]
    logs = firebase_service.list("ai_usage_logs", AIUsageLog, filters=filters)
    return logs

@router.get("/{tenant_id}/summary")
async def get_usage_summary(tenant_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    if tenant_id != psychologist_id:
        raise HTTPException(status_code=403, detail="Acesso negado.")
    filters = [("tenant_id", "==", psychologist_id)]
    logs = firebase_service.list("ai_usage_logs", AIUsageLog, filters=filters)
    
    total_tokens = sum(log.total_tokens for log in logs)
    total_cost_usd = sum(log.estimated_cost_usd for log in logs)
    total_cost_brl = sum(log.estimated_cost_brl for log in logs)
    
    return {
        "tenant_id": psychologist_id,
        "total_tokens": total_tokens,
        "total_cost_usd": total_cost_usd,
        "total_cost_brl": total_cost_brl,
        "interaction_count": len(logs)
    }
