"""Admin AI Tool Calls Module

Endpoints for auditing AI tool call history.
Extracted from the monolithic admin.py.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any

from app.services.auth import get_current_user, is_owner
from app.services.firebase import firebase_service
from ._shared import (
    _ensure_owner,
    _to_iso,
    _to_iso_deep,
    _coerce_datetime,
    _decode_cursor,
)

router = APIRouter(prefix="/admin", tags=["admin"])


# ============================================================================
# Local Helpers (admin.py version — uses timestamp_field)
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


@router.get("/ai-tool-calls")
async def list_ai_tool_calls(
    tenant_id: Optional[str] = Query(default=None, max_length=120),
    agent_name: Optional[str] = Query(default=None, max_length=120),
    tool_name: Optional[str] = Query(default=None, max_length=120),
    success: Optional[bool] = Query(default=None),
    page_size: int = Query(default=50, ge=1, le=200),
    cursor: Optional[str] = Query(default=None, max_length=1024),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)

    from firebase_admin import firestore as firebase_firestore

    query = firebase_service.db.collection("ai_tool_calls")
    normalized_agent = (agent_name or "").strip().lower()
    normalized_tool = (tool_name or "").strip().lower()

    if tenant_id:
        query = query.where("tenant_id", "==", tenant_id)
    if normalized_agent:
        query = query.where("agent_name", "==", normalized_agent)
    if normalized_tool:
        query = query.where("tool_name", "==", normalized_tool)
    if success is not None:
        query = query.where("success", "==", bool(success))

    query = query.order_by("timestamp", direction=firebase_firestore.Query.DESCENDING)
    query = query.order_by("id", direction=firebase_firestore.Query.DESCENDING)

    decoded_cursor = _decode_cursor(cursor)
    if decoded_cursor:
        cursor_ts = _coerce_datetime(decoded_cursor.get("ts"))
        cursor_id = str(decoded_cursor.get("id") or "").strip()
        if cursor_ts and cursor_id:
            query = query.start_after({"timestamp": cursor_ts, "id": cursor_id})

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
                "user_id": data.get("user_id"),
                "agent_name": data.get("agent_name"),
                "tool_name": data.get("tool_name"),
                "tool_args_preview": data.get("tool_args_preview"),
                "result_preview": data.get("result_preview"),
                "duration_ms": data.get("duration_ms"),
                "success": data.get("success"),
                "error_message": data.get("error_message"),
                "trace_id": data.get("trace_id"),
                "metadata": _to_iso_deep(data.get("metadata")),
                "timestamp": data.get("timestamp"),
            }
        )

    next_cursor = _build_next_cursor(item=items[-1], timestamp_field="timestamp") if items and has_more else None

    return {
        "items": [
            {
                **item,
                "timestamp": _to_iso(item.get("timestamp")),
            }
            for item in items
        ],
        "page_size": page_size,
        "has_more": has_more,
        "next_cursor": next_cursor,
        "filters": {
            "tenant_id": tenant_id,
            "agent_name": agent_name,
            "tool_name": tool_name,
            "success": success,
            "cursor": cursor,
        },
    }
