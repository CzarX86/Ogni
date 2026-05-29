"""Admin AI Tool Calls Module

Endpoints for auditing AI tool call history.
Extracted from the monolithic admin.py. Migrated to Supabase.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any

from app.services.auth import get_current_user, is_owner
from app.services.supabase import get_supabase_client
from ._shared import (
    _ensure_owner,
    _to_iso,
    _to_iso_deep,
    _coerce_datetime,
    _decode_cursor,
)

router = APIRouter(prefix="/admin", tags=["admin"])

AI_TOOL_CALLS_TABLE = "ai_tool_calls"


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

    supabase = get_supabase_client()
    query = supabase.table(AI_TOOL_CALLS_TABLE).select("*")
    normalized_tool = (tool_name or "").strip().lower()

    if tenant_id:
        query = query.eq("psychologist_id", tenant_id)
    if normalized_tool:
        query = query.eq("tool_name", normalized_tool)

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
                "tenant_id": row.get("psychologist_id"),
                "user_id": row.get("psychologist_id"),
                "agent_name": None,
                "tool_name": row.get("tool_name"),
                "tool_args_preview": None,
                "result_preview": None,
                "duration_ms": row.get("duration_ms"),
                "success": row.get("success"),
                "error_message": None,
                "trace_id": None,
                "metadata": {},
                "timestamp": row.get("created_at"),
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
