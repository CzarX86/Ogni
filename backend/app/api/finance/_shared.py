"""Finance Shared Utilities Module"""
from datetime import datetime, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo

from fastapi import HTTPException

TZ_BRT = ZoneInfo("America/Sao_Paulo")


def _ensure_owner(owner: bool) -> None:
    """Ensure user is owner, raise 403 if not."""
    if not owner:
        raise HTTPException(status_code=403, detail="Acesso restrito.")


def _to_iso(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _to_iso_deep(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, list):
        return [_to_iso_deep(item) for item in value]
    if isinstance(value, dict):
        return {k: _to_iso_deep(v) for k, v in value.items()}
    return value


def _coerce_datetime(value: Any) -> Optional[datetime]:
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
    try:
        return float(value)
    except Exception:
        return default


def _normalize_money(value: Any) -> float:
    return _coerce_float(value, 0.0)


def _validate_period(start: str, end: str) -> None:
    if not start or not end:
        raise ValueError("Start and end dates are required")


def _period_bounds(start: str, end: str) -> tuple:
    return start, end
