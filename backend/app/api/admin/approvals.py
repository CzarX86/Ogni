"""Admin Approvals Module

Endpoints for managing AI approval tasks (human-in-the-loop decisions).
Extracted from the monolithic admin.py. Migrated to Supabase.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

from app.services.auth import get_current_user, is_owner
from app.services.supabase import get_supabase_client
from app.services.approval_manager import approval_manager
from ._shared import (
    _ensure_owner,
    _to_iso,
    _to_iso_deep,
    _coerce_datetime,
    _decode_cursor,
)

router = APIRouter(prefix="/admin", tags=["admin"])


# ============================================================================
# Pydantic Models
# ============================================================================


class HLApprovalDecisionPayload(BaseModel):
    decision: str = Field(..., pattern="^(approved|rejected)$")
    decision_note: Optional[str] = Field(default=None, max_length=1200)


# ============================================================================
# Local Helpers
# ============================================================================


def _build_next_cursor(*, item: Dict[str, Any], timestamp_field: str) -> Optional[str]:
    """Build next page cursor from last item."""
    raw_ts = item.get(timestamp_field)
    normalized_ts = _to_iso(raw_ts)
    cursor_id = str(item.get("id") or "").strip()
    if not normalized_ts or not cursor_id:
        return None
    import base64
    import json
    serialized = json.dumps({"ts": normalized_ts, "id": cursor_id}, ensure_ascii=True, separators=(",", ":"))
    return base64.urlsafe_b64encode(serialized.encode("utf-8")).decode("utf-8")


# ============================================================================
# API Endpoints
# ============================================================================


@router.get("/approvals")
async def list_approval_tasks(
    tenant_id: Optional[str] = Query(default=None, max_length=120),
    requester_id: Optional[str] = Query(default=None, max_length=120),
    status: Optional[str] = Query(default=None, max_length=20),
    page_size: int = Query(default=50, ge=1, le=200),
    cursor: Optional[str] = Query(default=None, max_length=1024),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)

    supabase = get_supabase_client()
    query = supabase.table(approval_manager.COLLECTION).select("*")
    normalized_status = (status or "").strip().lower()

    if tenant_id:
        query = query.eq("tenant_id", tenant_id)
    if requester_id:
        query = query.eq("requester_id", requester_id)
    if normalized_status:
        query = query.eq("status", normalized_status)

    query = query.order("created_at", desc=True)

    decoded_cursor = _decode_cursor(cursor)
    if decoded_cursor:
        cursor_ts = _coerce_datetime(decoded_cursor.get("ts"))
        if cursor_ts:
            query = query.lt("created_at", cursor_ts)

    result = query.limit(page_size + 1).execute()
    rows = result.data or []
    has_more = len(rows) > page_size
    rows = rows[:page_size]

    items: List[Dict[str, Any]] = []
    for row in rows:
        items.append(
            {
                "id": row.get("id"),
                "tenant_id": row.get("tenant_id"),
                "requester_id": row.get("requester_id"),
                "approval_type": row.get("approval_type"),
                "status": row.get("status"),
                "source_agent": row.get("source_agent"),
                "context_type": row.get("context_type"),
                "context_id": row.get("context_id"),
                "payload": _to_iso_deep(row.get("payload") or {}),
                "reason": row.get("reason"),
                "decision_by": row.get("decision_by"),
                "decision_note": row.get("decision_note"),
                "decided_at": _to_iso(row.get("decided_at")),
                "expires_at": _to_iso(row.get("expires_at")),
                "created_at": row.get("created_at"),
                "updated_at": _to_iso(row.get("updated_at")),
            }
        )

    next_cursor = _build_next_cursor(item=items[-1], timestamp_field="created_at") if items and has_more else None

    return {
        "items": [
            {
                **item,
                "created_at": _to_iso(item.get("created_at")),
            }
            for item in items
        ],
        "page_size": page_size,
        "has_more": has_more,
        "next_cursor": next_cursor,
        "filters": {
            "tenant_id": tenant_id,
            "requester_id": requester_id,
            "status": status,
            "cursor": cursor,
        },
    }


@router.post("/approvals/{task_id}/decision")
async def decide_approval_task(
    task_id: str,
    payload: HLApprovalDecisionPayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)

    decision_by = str(user.get("uid") or "owner")
    task = approval_manager.decide_task(
        task_id=task_id,
        decision=payload.decision,
        decision_by=decision_by,
        decision_note=payload.decision_note,
    )
    if not task:
        raise HTTPException(status_code=404, detail="Tarefa de aprovacao nao encontrada.")

    return {
        "message": "Decisao registrada com sucesso.",
        "task": _to_iso_deep(task.model_dump()),
    }


@router.post("/approvals/expire-pending")
async def expire_pending_approvals(
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    expired = approval_manager.expire_pending_tasks()
    return {
        "message": "Rotina de expiracao executada.",
        "expired": int(expired),
    }
