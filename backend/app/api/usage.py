"""AI usage endpoints and helpers.

Provides utilities to normalize usage log token counts and estimate costs
using the ``usage_tracker``. Exposes tenant-limited endpoints to retrieve
usage summaries, logs and statements.
"""

from fastapi import APIRouter, Depends, HTTPException
from app.services.supabase import get_supabase_client
from app.services.auth import get_psychologist_id
from app.services.usage_tracker import usage_tracker
from app.models.schemas import AIUsageLog
from typing import List, Optional
from datetime import datetime

router = APIRouter(prefix="/usage", tags=["usage"])


def _normalize_usage_log(log: AIUsageLog, pricing_rules=None) -> AIUsageLog:
    """Normalize token counts and estimate cost for a single usage log.

    Ensures integer token counts and computes estimated USD/BRL costs via
    ``usage_tracker.estimate_cost`` when tokens are present.

    Args:
        log: AIUsageLog Pydantic model instance.
        pricing_rules: Optional pricing rules passed to the estimator.

    Returns:
        A new ``AIUsageLog`` instance with additional fields
        ``estimated_cost_usd`` and ``estimated_cost_brl``.
    """
    input_tokens = int(getattr(log, "input_tokens", 0) or 0)
    output_tokens = int(getattr(log, "output_tokens", 0) or 0)
    total_tokens = int(getattr(log, "total_tokens", 0) or 0)
    if total_tokens <= 0 and (input_tokens + output_tokens) > 0:
        total_tokens = input_tokens + output_tokens

    cost_usd = 0.0
    cost_brl = 0.0
    if total_tokens > 0:
        cost_usd, cost_brl = usage_tracker.estimate_cost(
            model=str(getattr(log, "model", "") or ""),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            at=getattr(log, "timestamp", None),
            pricing_rules=pricing_rules,
        )

    return log.model_copy(
        update={
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "estimated_cost_usd": cost_usd,
            "estimated_cost_brl": cost_brl,
        }
    )


def _normalized_usage_logs(logs: List[AIUsageLog]) -> List[AIUsageLog]:
    """Apply normalization and cost estimation to a list of logs."""
    pricing_rules = usage_tracker.list_pricing_rules()
    return [_normalize_usage_log(log, pricing_rules=pricing_rules) for log in logs]


def _query_usage_logs(*, tenant_id: str, user_id: Optional[str] = None,
                      call_type: Optional[str] = None,
                      start_date: Optional[str] = None,
                      end_date: Optional[str] = None,
                      limit: Optional[int] = None) -> List[AIUsageLog]:
    """Query ai_usage_logs table with optional filters, returning AIUsageLog instances."""
    supabase = get_supabase_client()
    query = supabase.table("ai_usage_logs").select("*").eq("tenant_id", tenant_id)
    if call_type:
        query = query.eq("call_type", call_type)
    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date)
            if len(start_date) == 10:
                start_dt = start_dt.replace(hour=0, minute=0, second=0, microsecond=0)
            query = query.gte("timestamp", start_dt.isoformat())
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_date format. Use ISO.")
    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date)
            if len(end_date) == 10:
                end_dt = end_dt.replace(hour=23, minute=59, second=59, microsecond=999999)
            query = query.lte("timestamp", end_dt.isoformat())
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end_date format. Use ISO.")
    if limit:
        query = query.limit(limit)
    result = query.execute()
    return [AIUsageLog(**item) for item in (result.data or [])]


@router.get("/summary")
async def get_usage_summary_me(psychologist_id: str = Depends(get_psychologist_id)):
    """Return a brief usage summary for the authenticated tenant.

    The summary aggregates tokens and estimated costs for logs belonging
    to the requesting user.
    """
    logs = _query_usage_logs(tenant_id=psychologist_id, user_id=psychologist_id)
    # Only logs created by the current user
    logs = [log for log in logs if log.user_id == psychologist_id]
    logs = _normalized_usage_logs(logs)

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
    """List normalized usage logs for the calling tenant."""
    logs = _query_usage_logs(tenant_id=psychologist_id)
    logs = [log for log in logs if log.user_id == psychologist_id]
    return _normalized_usage_logs(logs)


@router.get("/statement")
async def get_usage_statement(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    call_type: Optional[str] = None,
    limit: int = 200,
    psychologist_id: str = Depends(get_psychologist_id)
):
    """Return a statement (paginated list) of usage logs.

    Supports optional filtering by call type and date range. The returned
    items are normalized usage log dicts sorted newest-first.
    """
    logs = _query_usage_logs(
        tenant_id=psychologist_id,
        call_type=call_type,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )
    logs = [log for log in logs if log.user_id == psychologist_id]
    logs = _normalized_usage_logs(logs)

    # Sort newest first
    logs.sort(key=lambda x: x.timestamp, reverse=True)

    return {
        "items": [log.model_dump() for log in logs],
        "count": len(logs)
    }


@router.get("/{tenant_id}", response_model=List[AIUsageLog])
async def get_tenant_usage(tenant_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    """Return normalized usage logs for a tenant.

    The calling user must be the same tenant; otherwise a 403 is returned.
    """
    if tenant_id != psychologist_id:
        raise HTTPException(status_code=403, detail="Acesso negado.")
    logs = _query_usage_logs(tenant_id=psychologist_id)
    return _normalized_usage_logs(logs)


@router.get("/{tenant_id}/summary")
async def get_usage_summary(tenant_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    """Return a summary of usage logs for a tenant.

    The calling user must be the same tenant; otherwise a 403 is returned.
    """
    if tenant_id != psychologist_id:
        raise HTTPException(status_code=403, detail="Acesso negado.")
    logs = _query_usage_logs(tenant_id=psychologist_id)
    logs = _normalized_usage_logs(logs)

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
