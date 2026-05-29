"""Admin Approvals Module

Endpoints for managing AI approval tasks (human-in-the-loop decisions).
Extracted from the monolithic admin.py.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

from app.services.auth import get_current_user, is_owner
from app.services.firebase import firebase_service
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
    """Build next page cursor from last item (admin.py version)."""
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

    from firebase_admin import firestore as firebase_firestore

    query = firebase_service.db.collection(approval_manager.COLLECTION)
    normalized_status = (status or "").strip().lower()

    if tenant_id:
        query = query.where("tenant_id", "==", tenant_id)
    if requester_id:
        query = query.where("requester_id", "==", requester_id)
    if normalized_status:
        query = query.where("status", "==", normalized_status)

    query = query.order_by("created_at", direction=firebase_firestore.Query.DESCENDING)
    query = query.order_by("id", direction=firebase_firestore.Query.DESCENDING)

    decoded_cursor = _decode_cursor(cursor)
    if decoded_cursor:
        cursor_ts = _coerce_datetime(decoded_cursor.get("ts"))
        cursor_id = str(decoded_cursor.get("id") or "").strip()
        if cursor_ts and cursor_id:
            query = query.start_after({"created_at": cursor_ts, "id": cursor_id})

    docs = list(query.limit(page_size + 1).stream())
    has_more = len(docs) > page_size
    docs = docs[:page_size]

    items: List[Dict[str, Any]] = []
    for doc in docs:
        data = doc.to_dict() or {}

        items.append(
            {
                "id": data.get("id") or doc.id,
                "tenant_id": data.get("tenant_id"),
                "requester_id": data.get("requester_id"),
                "approval_type": data.get("approval_type"),
                "status": data.get("status"),
                "source_agent": data.get("source_agent"),
                "context_type": data.get("context_type"),
                "context_id": data.get("context_id"),
                "payload": _to_iso_deep(data.get("payload") or {}),
                "reason": data.get("reason"),
                "decision_by": data.get("decision_by"),
                "decision_note": data.get("decision_note"),
                "decided_at": _to_iso(data.get("decided_at")),
                "expires_at": _to_iso(data.get("expires_at")),
                "created_at": data.get("created_at"),
                "updated_at": _to_iso(data.get("updated_at")),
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
