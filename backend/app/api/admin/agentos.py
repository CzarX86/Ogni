"""Admin AgentOS Management Module

Endpoints for managing AgentOS access and monitoring.
Migrated from firebase_service to supabase-py for most operations.
ai_action_events remains in Firestore (no Supabase table yet).
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone, timedelta

from app.services.auth import get_current_user, is_owner, resolve_tenant_id
from app.services.agentos import (
    AgentOSConfig,
    get_token_manager,
    require_agentos_token,
    create_agentos_router,
)
from app.services.supabase import get_supabase_client
from app.services.firebase import firebase_service
from app.services.usage_tracker import usage_tracker
from ._shared import _ensure_owner, _to_iso_deep

router = APIRouter(prefix="/admin/agentos", tags=["admin-agentos"])

AI_TOOL_CALLS_TABLE = "ai_tool_calls"
AI_USAGE_LOGS_TABLE = "ai_usage_logs"


class AgentOSTokenResponse(BaseModel):
    token: str
    expires_in: int
    token_type: str = "Bearer"


@router.post("/token", response_model=AgentOSTokenResponse)
async def get_agentos_access_token(
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    tenant_id = resolve_tenant_id(user)
    token_manager = get_token_manager()
    token = token_manager.create_token(
        user_id=user.get("user_id"),
        tenant_id=tenant_id,
    )
    config = AgentOSConfig()
    return AgentOSTokenResponse(
        token=token,
        expires_in=config.token_expiry_hours * 3600,
        token_type="Bearer",
    )


@router.get("/status")
async def get_agentos_system_status(
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    config = AgentOSConfig()
    return {
        "enabled": config.enable,
        "base_url": config.base_url,
        "api_url": config.api_url,
        "token_expiry_hours": config.token_expiry_hours,
        "agentos_installed": config.enable,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/usage")
async def get_agentos_usage_stats(
    days: int = 30,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    tool_calls_result = (
        supabase.table(AI_TOOL_CALLS_TABLE)
        .select("*")
        .gte("created_at", cutoff.isoformat())
        .order("created_at", desc=True)
        .limit(100)
        .execute()
    )
    tool_calls_rows = tool_calls_result.data or []
    total_calls = len(tool_calls_rows)
    successful_calls = sum(1 for row in tool_calls_rows if row.get("success", False))

    usage_logs_result = (
        supabase.table(AI_USAGE_LOGS_TABLE)
        .select("*")
        .gte("created_at", cutoff.isoformat())
        .order("created_at", desc=True)
        .limit(100)
        .execute()
    )
    usage_logs_rows = usage_logs_result.data or []
    total_tokens = sum(
        (row.get("input_tokens") or 0) + (row.get("output_tokens") or 0)
        for row in usage_logs_rows
    )
    total_cost = 0.0

    return {
        "period_days": days,
        "tool_calls": {
            "total": total_calls,
            "successful": successful_calls,
            "failed": total_calls - successful_calls,
        },
        "usage": {
            "total_tokens": total_tokens,
            "estimated_cost_usd": total_cost,
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/actions")
async def list_agent_actions(
    limit: int = 50,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)

    db = firebase_service.db
    query = (
        db.collection("ai_action_events")
        .order_by("timestamp", direction="DESCENDING")
        .limit(limit)
        .get()
    )

    actions = []
    for doc in query:
        data = doc.to_dict()
        actions.append({"id": doc.id, **data})

    return {"actions": _to_iso_deep(actions)}
