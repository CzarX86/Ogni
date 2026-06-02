from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.services.supabase import get_supabase_client

FEATURE_GRANTS_TABLE = "feature_grants"
FEATURE_GRANTS_COLLECTION = FEATURE_GRANTS_TABLE  # backwards compatibility


def _coerce_datetime(value: Any) -> Optional[datetime]:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                return parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc)
        except Exception:
            return None
    return None


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def resolve_feature_access(
    *,
    user_id: str,
    tenant_id: str,
    feature_code: str,
    at: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Resolve feature permission combining grants and plan-based fallback.

    Returns {allowed: bool, limit_value: float|None, source: 'grant'|'plan', grant_id?, expires_at?}
    """

    now = _coerce_datetime(at) or _now_utc()
    code = (feature_code or "").strip()
    if not code:
        return {"allowed": False, "limit_value": None, "source": "plan"}

    supabase = get_supabase_client()
    result = supabase.table(FEATURE_GRANTS_TABLE).select("*").eq(
        "psychologist_id", tenant_id
    ).eq("feature_key", code).execute()

    valid: list[Dict[str, Any]] = []
    for row in result.data:
        expires_at = _coerce_datetime(row.get("expires_at"))
        if expires_at and expires_at < now:
            continue
        grant_type = "allow" if row.get("enabled") else "limit"
        valid.append({"id": row["id"], **row, "grant_type": grant_type, "expires_at": expires_at})

    if valid:
        # Order: nearer expiration first, then allow before limit
        def sort_key(item: Dict[str, Any]):
            expires_at = item.get("expires_at") or datetime.max.replace(tzinfo=timezone.utc)
            grant_type = str(item.get("grant_type") or "")
            allow_priority = 0 if grant_type == "allow" else 1
            return (expires_at, allow_priority)

        valid.sort(key=sort_key)
        top = valid[0]
        grant_type = str(top.get("grant_type") or "")
        limit_value = top.get("limits") if grant_type == "limit" else None
        try:
            limit_value = float(limit_value) if limit_value is not None else None
        except Exception:
            limit_value = None
        return {
            "allowed": True if grant_type == "allow" else True,
            "limit_value": limit_value if grant_type == "limit" else None,
            "source": "grant",
            "grant_id": top.get("id"),
            "expires_at": top.get("expires_at").isoformat() if top.get("expires_at") else None,
        }

    # Fallback to plan evaluation handled by caller
    return {"allowed": False, "limit_value": None, "source": "plan"}
