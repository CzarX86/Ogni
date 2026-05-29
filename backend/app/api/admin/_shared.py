"""Admin Shared Utilities Module

Common helper functions used across admin domain modules.
"""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from typing import Any, Dict, List, Optional
import base64
import json

from fastapi import HTTPException
from pydantic import BaseModel

TZ_BRT = ZoneInfo("America/Sao_Paulo")


# ============================================================================
# Permission & Validation Helpers
# ============================================================================

def _ensure_owner(owner: bool) -> None:
    """Ensure user is owner, raise 403 if not."""
    if not owner:
        raise HTTPException(status_code=403, detail="Acesso restrito.")


# ============================================================================
# DateTime Helpers
# ============================================================================

def _to_iso(value: Any) -> Any:
    """Convert datetime to ISO format."""
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _to_iso_deep(value: Any) -> Any:
    """Recursively convert datetimes in lists/dicts to ISO format."""
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, list):
        return [_to_iso_deep(item) for item in value]
    if isinstance(value, dict):
        return {k: _to_iso_deep(v) for k, v in value.items()}
    return value


def _coerce_datetime(value: Any) -> Optional[datetime]:
    """Coerce value to UTC datetime."""
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=TZ_BRT)
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except Exception:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=TZ_BRT)
        return parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return None


def _coerce_float(value: Any, default: float = 0.0) -> float:
    """Coerce value to float with default."""
    try:
        return float(value)
    except Exception:
        return default


def _shift_month_start(dt: datetime, months: int) -> datetime:
    """Shift datetime by months to month start."""
    month = dt.month - 1 + months
    year = dt.year + month // 12
    month = month % 12 + 1
    return datetime(year, month, 1, tzinfo=TZ_BRT)


def _month_key(dt: datetime) -> str:
    """Generate YYYY-MM key from datetime."""
    return dt.strftime("%Y-%m")


def _month_label(key: str) -> str:
    """Generate MM/YYYY label from key."""
    try:
        dt = datetime.strptime(key, "%Y-%m")
        return dt.strftime("%m/%Y")
    except Exception:
        return key


def _tomorrow_brt_midnight_utc() -> datetime:
    """Get tomorrow midnight BRT in UTC."""
    now_brt = datetime.now(TZ_BRT)
    tomorrow_brt = now_brt.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    return tomorrow_brt.astimezone(timezone.utc).replace(tzinfo=None)


# ============================================================================
# Pagination Helpers
# ============================================================================

def _encode_cursor(payload: Dict[str, Any]) -> str:
    """Base64 encode cursor for pagination."""
    serialized = json.dumps(payload, ensure_ascii=True, separators=(",", ":"))
    return base64.urlsafe_b64encode(serialized.encode("utf-8")).decode("utf-8")


def _decode_cursor(value: Optional[str]) -> Optional[Dict[str, Any]]:
    """Base64 decode cursor from pagination."""
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        decoded = base64.urlsafe_b64decode(raw.encode("utf-8")).decode("utf-8")
        payload = json.loads(decoded)
        return payload if isinstance(payload, dict) else None
    except Exception:
        return None


def _build_next_cursor(item: Dict[str, Any], sort_keys: List[str]) -> Optional[str]:
    """Build next page cursor from item."""
    cursor_payload = {k: item.get(k) for k in sort_keys if item.get(k) is not None}
    if not cursor_payload:
        return None
    return _encode_cursor(cursor_payload)


# ============================================================================
# Subscription Helpers
# ============================================================================

def _monthly_subscription_amount(amount: float, billing_cycle: str) -> float:
    """Normalize subscription amount to monthly."""
    if billing_cycle == "monthly":
        return amount
    if billing_cycle == "yearly":
        return amount / 12
    return amount


# ============================================================================
# Data Fetching Helpers
# ============================================================================

async def _get_psychologist_data(psychologist_id: str) -> Optional[Dict]:
    """Fetch psychologist data from Supabase."""
    from app.services.supabase import get_supabase_client
    supabase = get_supabase_client()
    result = supabase.table("psychologists").select("*").eq("id", psychologist_id).execute()
    if result.data:
        return result.data[0]
    return None


def _auth_whatsapp_instance_name() -> str:
    """Get WhatsApp instance name from environment."""
    import os
    return os.getenv("WHATSAPP_AUTH_INSTANCE_NAME", "whatsapp-auth")


# ============================================================================
# Response Normalization Helpers
# ============================================================================

def _extract_json_array(text: str) -> List[Any]:
    """Extract JSON array from text response."""
    import re
    match = re.search(r"\[.*\]", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except Exception:
            return []
    return []


def _is_not_found(result: Any) -> bool:
    """Check if result indicates not found."""
    return result is None or (isinstance(result, dict) and result.get("error") == "not_found")


def _is_already_exists(result: Any) -> bool:
    """Check if result indicates already exists."""
    return isinstance(result, dict) and result.get("error") == "already_exists"


def _build_psychologist_summary(doc: Dict) -> Dict:
    """Build psychologist summary from Supabase/PostgreSQL row."""
    return {
        "id": doc.get("id"),
        "name": doc.get("name"),
        "email": doc.get("email"),
        "crp": doc.get("crp"),
        "setup_completed": doc.get("setup_completed", False),
        "subscription_status": doc.get("subscription", {}).get("status", "inactive"),
        "subscription_plan": doc.get("subscription", {}).get("plan_name", "Unknown"),
    }


def _normalize_string_list(value: Any) -> List[str]:
    """Normalize list to strings."""
    if not value:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(v) for v in value]
    return []


def _normalize_money(value: Any) -> float:
    """Normalize value to money (float)."""
    try:
        return float(value)
    except Exception:
        return 0.0


def _normalize_assignment_status(status: str) -> str:
    """Normalize assignment status."""
    valid = {"active", "inactive", "pending"}
    return status if status in valid else "active"


def _normalize_additional_services(services: Any) -> List[Dict]:
    """Normalize additional services list."""
    if not services:
        return []
    if isinstance(services, list):
        return [dict(s) if isinstance(s, dict) else {"name": str(s)} for s in services]
    return []


# ============================================================================
# Auth & Claims Helpers
# ============================================================================

def _extract_claim_roles(claims: Dict) -> List[str]:
    """Extract roles from auth claims."""
    roles = claims.get("roles", [])
    if isinstance(roles, str):
        return [roles]
    return roles if isinstance(roles, list) else []


async def _resolve_auth_user(db, uid_or_email: str) -> Optional[Dict]:
    """Resolve user by UID or email via Supabase."""
    if not uid_or_email:
        return None
    from app.services.supabase import get_supabase_client
    supabase = get_supabase_client()

    # Try as UID first
    result = supabase.table("psychologists").select("*").eq("id", uid_or_email).execute()
    if result.data:
        return {"id": uid_or_email, **result.data[0]}

    # Try as email
    result = supabase.table("psychologists").select("*").eq("email", uid_or_email).limit(1).execute()
    if result.data:
        return {"id": result.data[0].get("id"), **result.data[0]}

    return None


async def _get_claim_psychologist_ids(db, claims: Dict) -> List[str]:
    """Get psychologist IDs from claims."""
    psychologist_ids = claims.get("psychologist_ids", [])
    if isinstance(psychologist_ids, str):
        psychologist_ids = [psychologist_ids]
    return psychologist_ids if isinstance(psychologist_ids, list) else []


def _build_accountant_claims(claims: Dict, psychologist_ids: List[str]) -> Dict:
    """Build accountant claims structure."""
    return {
        "uid": claims.get("uid"),
        "email": claims.get("email"),
        "display_name": claims.get("display_name"),
        "psychologist_ids": psychologist_ids,
        "roles": _extract_claim_roles(claims),
    }


def _remove_psychologist_from_claims(claims: Dict, psychologist_id: str) -> Dict:
    """Remove psychologist from claims."""
    psychologist_ids = claims.get("psychologist_ids", [])
    if psychologist_id in psychologist_ids:
        psychologist_ids.remove(psychologist_id)
    return {**claims, "psychologist_ids": psychologist_ids}


async def _upsert_accountant_profile_from_auth(db, claims: Dict) -> Dict:
    """Upsert accountant profile from auth claims via Supabase."""
    uid = claims.get("uid")
    if not uid:
        raise HTTPException(status_code=400, detail="UID not found in claims")
    from app.services.supabase import get_supabase_client
    supabase = get_supabase_client()

    existing = supabase.table("accountant_profiles").select("*").eq("uid", uid).execute()
    if existing.data:
        return {"id": existing.data[0].get("id"), **existing.data[0]}

    # Create new
    payload = {
        "uid": uid,
        "email": claims.get("email"),
        "display_name": claims.get("display_name"),
    }
    result = supabase.table("accountant_profiles").insert(payload).execute()
    created = result.data[0] if result.data else payload
    return {"id": created.get("id"), **created}


async def _latest_accountant_lead_by_email(db, email: str) -> Optional[Dict]:
    """Get latest accountant lead by email via Supabase."""
    from app.services.supabase import get_supabase_client
    supabase = get_supabase_client()
    result = supabase.table("accountant_leads").select("*").eq("email", email).order("created_at", desc=True).limit(1).execute()
    if result.data:
        return {"id": result.data[0].get("id"), **result.data[0]}
    return None
