"""Admin AgentOS Management Module

Endpoints for managing AgentOS access and monitoring.
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner, resolve_tenant_id
from app.services.agentos import (
    AgentOSConfig,
    get_token_manager,
    require_agentos_token,
    create_agentos_router,
)
from app.services.firebase import firebase_service
from app.services.usage_tracker import usage_tracker
from ._shared import _ensure_owner, _to_iso_deep

router = APIRouter(prefix="/admin/agentos", tags=["admin-agentos"])


class AgentOSTokenResponse(BaseModel):
    token: str
    expires_in: int
    token_type: str = "Bearer"


@router.post("/token", response_model=AgentOSTokenResponse)
async def get_agentos_access_token(
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Get AgentOS access token for admin user."""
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
    """Get AgentOS system status."""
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
    """Get AgentOS usage statistics."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    from datetime import timedelta
    
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    
    # Get AI tool calls
    tool_calls = []
    query = (
        db.collection("ai_tool_calls")
        .where("timestamp", ">=", cutoff)
        .order_by("timestamp", direction="DESCENDING")
        .limit(100)
        .get()
    )
    
    total_calls = len(query)
    successful_calls = sum(1 for doc in query if doc.to_dict().get("success", False))
    
    # Get AI usage logs
    usage_logs = []
    query = (
        db.collection("ai_usage_logs")
        .where("timestamp", ">=", cutoff)
        .order_by("timestamp", direction="DESCENDING")
        .limit(100)
        .get()
    )
    
    total_tokens = sum(doc.to_dict().get("total_tokens", 0) for doc in query)
    total_cost = sum(doc.to_dict().get("estimated_cost_usd", 0.0) for doc in query)
    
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
    """List recent agent actions."""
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
