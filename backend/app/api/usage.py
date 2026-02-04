from fastapi import APIRouter, Depends
from app.services.firebase import firebase_service
from app.models.schemas import AIUsageLog
from typing import List

router = APIRouter(prefix="/usage", tags=["usage"])



@router.get("/{tenant_id}", response_model=List[AIUsageLog])
async def get_tenant_usage(tenant_id: str):
    filters = [("tenant_id", "==", tenant_id)]
    logs = firebase_service.list("ai_usage_logs", AIUsageLog, filters=filters)
    return logs

@router.get("/{tenant_id}/summary")
async def get_usage_summary(tenant_id: str):
    filters = [("tenant_id", "==", tenant_id)]
    logs = firebase_service.list("ai_usage_logs", AIUsageLog, filters=filters)
    
    total_tokens = sum(log.total_tokens for log in logs)
    total_cost_usd = sum(log.estimated_cost_usd for log in logs)
    total_cost_brl = sum(log.estimated_cost_brl for log in logs)
    
    return {
        "tenant_id": tenant_id,
        "total_tokens": total_tokens,
        "total_cost_usd": total_cost_usd,
        "total_cost_brl": total_cost_brl,
        "interaction_count": len(logs)
    }
