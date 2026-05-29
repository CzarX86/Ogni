from __future__ import annotations

import os
from copy import deepcopy
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo
from typing import Any, Dict, List, Optional

from app.services.supabase import get_supabase_client


DEFAULT_PLAN_CODE = "pro"
BILLING_MATRIX_COLLECTION = os.getenv("BILLING_MATRIX_COLLECTION", "billing_package_matrix")
TZ_BRT = ZoneInfo("America/Sao_Paulo")

_BILLING_CATALOG: Dict[str, Dict[str, Any]] = {
    "free": {
        "plan_code": "free",
        "plan_name": "Free Teste",
        "subscription_amount": 0.0,
        "billing_cycle": "monthly",
        "currency": "BRL",
        "payment_mode": "mock",
        "payment_fee_included": False,
        "checkout_fee_percent": 3.99,
        "included_tokens_monthly": 30000,
        "token_overage_unit_price": 0.000040,
        "accountant_payout_fee_percent": 2.50,
        "ai_feature_prices": {
            "advanced_summary": 9.90,
            "diagnostic_support": 14.90,
            "voice_insights": 4.90,
        },
        "features_enabled": ["ai_playground"],
        "feature_limits": {
            "token_overage": 0,
        },
        "note": "Default free plan",
    },
    "pro": {
        "plan_code": "pro",
        "plan_name": "Pro",
        "subscription_amount": 149.90,
        "billing_cycle": "monthly",
        "currency": "BRL",
        "payment_mode": "mock",
        "payment_fee_included": False,
        "checkout_fee_percent": 1.99,
        "included_tokens_monthly": 180000,
        "token_overage_unit_price": 0.000028,
        "accountant_payout_fee_percent": 1.50,
        "ai_feature_prices": {
            "advanced_summary": 6.90,
            "diagnostic_support": 11.90,
            "voice_insights": 2.90,
        },
        "features_enabled": [
            "ai_playground",
            "advanced_summary",
            "diagnostic_support",
            "voice_insights",
            "token_overage",
        ],
        "feature_limits": {},
        "note": "Default pro plan",
    },
    "enterprise": {
        "plan_code": "enterprise",
        "plan_name": "Enterprise",
        "subscription_amount": 499.90,
        "billing_cycle": "monthly",
        "currency": "BRL",
        "payment_mode": "mock",
        "payment_fee_included": True,
        "checkout_fee_percent": 0.00,
        "included_tokens_monthly": 800000,
        "token_overage_unit_price": 0.000020,
        "accountant_payout_fee_percent": 0.75,
        "ai_feature_prices": {
            "advanced_summary": 0.00,
            "diagnostic_support": 0.00,
            "voice_insights": 0.00,
        },
        "features_enabled": [
            "ai_playground",
            "advanced_summary",
            "diagnostic_support",
            "voice_insights",
            "token_overage",
            "accountant_payout",
        ],
        "feature_limits": {},
        "note": "Default enterprise plan",
    },
}

_PLAN_ALIASES = {
    "free": "free",
    "free teste": "free",
    "trial": "free",
    "pro": "pro",
    "professional": "pro",
    "plano professional": "pro",
    "enterprise": "enterprise",
    "corp": "enterprise",
}


def normalize_plan_code(value: Optional[str]) -> str:
    return str(value or "").strip().lower()


def _coerce_datetime(value: Any) -> Optional[datetime]:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            # Assume BRT for naïve datetimes
            value = value.replace(tzinfo=TZ_BRT)
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day, tzinfo=TZ_BRT).astimezone(timezone.utc).replace(tzinfo=None)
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


def _to_iso(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _coerce_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def _coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def _normalize_billing_cycle(value: Any, fallback: str = "monthly") -> str:
    normalized = str(value or fallback).strip().lower()
    return "yearly" if normalized == "yearly" else "monthly"


def _normalize_ai_feature_prices(raw: Any, fallback: Dict[str, Any]) -> Dict[str, float]:
    source = raw if isinstance(raw, dict) else {}
    prices: Dict[str, float] = {}
    for key, value in source.items():
        feature_code = str(key or "").strip()
        if not feature_code:
            continue
        prices[feature_code] = max(0.0, _coerce_float(value, 0.0))

    if prices:
        return prices

    defaults: Dict[str, float] = {}
    for key, value in (fallback or {}).items():
        feature_code = str(key or "").strip()
        if not feature_code:
            continue
        defaults[feature_code] = max(0.0, _coerce_float(value, 0.0))
    return defaults


def _default_plan(code: str) -> Dict[str, Any]:
    if code in _BILLING_CATALOG:
        return deepcopy(_BILLING_CATALOG[code])
    fallback = deepcopy(_BILLING_CATALOG[DEFAULT_PLAN_CODE])
    fallback["plan_code"] = code
    fallback["plan_name"] = fallback.get("plan_name") or code.upper()
    return fallback


def _normalize_plan_payload(
    plan_code: str,
    source: Dict[str, Any],
    *,
    fallback: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    base = deepcopy(fallback or _default_plan(plan_code))
    payload: Dict[str, Any] = {
        "plan_code": plan_code,
        "plan_name": str(source.get("plan_name") or base.get("plan_name") or plan_code.upper()).strip() or plan_code.upper(),
        "subscription_amount": max(0.0, _coerce_float(source.get("subscription_amount"), _coerce_float(base.get("subscription_amount"), 0.0))),
        "billing_cycle": _normalize_billing_cycle(source.get("billing_cycle"), str(base.get("billing_cycle") or "monthly")),
        "currency": str(source.get("currency") or base.get("currency") or "BRL").strip().upper() or "BRL",
        "payment_mode": str(source.get("payment_mode") or base.get("payment_mode") or "mock").strip().lower() or "mock",
        "payment_fee_included": bool(source.get("payment_fee_included", base.get("payment_fee_included", False))),
        "checkout_fee_percent": max(0.0, min(100.0, _coerce_float(source.get("checkout_fee_percent"), _coerce_float(base.get("checkout_fee_percent"), 0.0)))),
        "included_tokens_monthly": max(0, _coerce_int(source.get("included_tokens_monthly"), _coerce_int(base.get("included_tokens_monthly"), 0))),
        "token_overage_unit_price": max(0.0, _coerce_float(source.get("token_overage_unit_price"), _coerce_float(base.get("token_overage_unit_price"), 0.0))),
        "accountant_payout_fee_percent": max(
            0.0,
            min(
                100.0,
                _coerce_float(
                    source.get("accountant_payout_fee_percent"),
                    _coerce_float(base.get("accountant_payout_fee_percent"), 0.0),
                ),
            ),
        ),
        "ai_feature_prices": _normalize_ai_feature_prices(
            source.get("ai_feature_prices"),
            base.get("ai_feature_prices") if isinstance(base.get("ai_feature_prices"), dict) else {},
        ),
        "features_enabled": source.get("features_enabled") or deepcopy(base.get("features_enabled") or []),
        "feature_limits": deepcopy(source.get("feature_limits") or base.get("feature_limits") or {}),
        "note": str(source.get("note") or base.get("note") or "").strip() or None,
    }

    effective_from = _coerce_datetime(source.get("effective_from"))
    if effective_from is not None:
        payload["effective_from"] = effective_from.isoformat()

    rule_id = str(source.get("id") or "").strip()
    if rule_id:
        payload["id"] = rule_id

    note = str(source.get("note") or "").strip()
    if note:
        payload["note"] = note

    for field in ["created_by", "updated_by", "source"]:
        value = source.get(field)
        if value is not None:
            payload[field] = value

    for field in ["created_at", "updated_at"]:
        value = source.get(field)
        if value is not None:
            payload[field] = _to_iso(value)

    return payload


def _matrix_doc_to_payload(data: dict) -> Optional[Dict[str, Any]]:
    plan_code = normalize_plan_code(data.get("plan_code") or "")
    if not plan_code:
        return None

    effective_from = _coerce_datetime(data.get("effective_from"))
    if effective_from is None:
        return None

    payload = _normalize_plan_payload(
        plan_code,
        {
            **data,
            "id": data.get("id") or data.get("_id"),
            "effective_from": effective_from,
        },
        fallback=_default_plan(plan_code),
    )
    payload["effective_from"] = effective_from.isoformat()
    payload["effective_from_brt"] = effective_from.astimezone(TZ_BRT).isoformat()
    payload["effective_tz"] = str(TZ_BRT)
    payload["id"] = str(payload.get("id") or "")
    return payload


def list_billing_matrix_versions(plan_code: Optional[str] = None) -> List[Dict[str, Any]]:
    normalized_filter = normalize_plan_code(plan_code)
    supabase = get_supabase_client()
    try:
        result = supabase.table("billing_matrix").select("*").execute()
        docs_data = result.data if result.data else []
    except Exception:
        return []

    items: List[Dict[str, Any]] = []
    for data in docs_data:
        payload = _matrix_doc_to_payload(data)
        if not payload:
            continue
        if normalized_filter and payload.get("plan_code") != normalized_filter:
            continue
        items.append(payload)

    items.sort(
        key=lambda item: (
            str(item.get("plan_code") or ""),
            _coerce_datetime(item.get("effective_from")) or datetime.min,
            str(item.get("id") or ""),
        ),
        reverse=True,
    )
    return items


def _resolve_effective_version_map(as_of: datetime) -> Dict[str, Dict[str, Any]]:
    resolved: Dict[str, Dict[str, Any]] = {}
    for item in list_billing_matrix_versions():
        plan_code = str(item.get("plan_code") or "").strip().lower()
        if not plan_code:
            continue
        effective_from = _coerce_datetime(item.get("effective_from"))
        if effective_from is None or effective_from > as_of:
            continue

        current = resolved.get(plan_code)
        if current is None:
            resolved[plan_code] = item
            continue

        current_effective = _coerce_datetime(current.get("effective_from")) or datetime.min
        if effective_from > current_effective:
            resolved[plan_code] = item
    return resolved


def list_billing_catalog(as_of: Optional[datetime] = None) -> Dict[str, Dict[str, Any]]:
    at = _coerce_datetime(as_of) or datetime.utcnow()
    effective_versions = _resolve_effective_version_map(at)

    plan_codes = set(_BILLING_CATALOG.keys()) | set(effective_versions.keys())
    catalog: Dict[str, Dict[str, Any]] = {}

    for code in sorted(plan_codes):
        version_payload = effective_versions.get(code)
        fallback = _default_plan(code)
        if version_payload is None:
            normalized = _normalize_plan_payload(code, fallback, fallback=fallback)
            normalized["source"] = "default"
            catalog[code] = normalized
            continue

        normalized = _normalize_plan_payload(code, version_payload, fallback=fallback)
        normalized["source"] = "versioned"
        catalog[code] = normalized

    return {code: deepcopy(payload) for code, payload in catalog.items()}


def get_plan_by_code(code: Optional[str], as_of: Optional[datetime] = None) -> Dict[str, Any]:
    normalized = normalize_plan_code(code)
    catalog = list_billing_catalog(as_of=as_of)

    if normalized and normalized in catalog:
        return deepcopy(catalog[normalized])

    default = catalog.get(DEFAULT_PLAN_CODE)
    if default:
        return deepcopy(default)

    if catalog:
        first_key = sorted(catalog.keys())[0]
        return deepcopy(catalog[first_key])

    return _default_plan(DEFAULT_PLAN_CODE)


def resolve_plan_code(subscription: Optional[Dict[str, Any]], as_of: Optional[datetime] = None) -> str:
    source = subscription or {}
    catalog = list_billing_catalog(as_of=as_of)
    catalog_codes = set(catalog.keys())

    plan_code = normalize_plan_code(str(source.get("platform_plan_code") or ""))
    if plan_code in catalog_codes:
        return plan_code

    plan_name = normalize_plan_code(str(source.get("plan_name") or ""))
    if plan_name in _PLAN_ALIASES:
        aliased = _PLAN_ALIASES[plan_name]
        if aliased in catalog_codes:
            return aliased

    if plan_name:
        for code, payload in catalog.items():
            if normalize_plan_code(str(payload.get("plan_name") or "")) == plan_name:
                return code

    if DEFAULT_PLAN_CODE in catalog_codes:
        return DEFAULT_PLAN_CODE

    return next(iter(sorted(catalog_codes)), DEFAULT_PLAN_CODE)


def resolve_plan(subscription: Optional[Dict[str, Any]], as_of: Optional[datetime] = None) -> Dict[str, Any]:
    code = resolve_plan_code(subscription, as_of=as_of)
    return get_plan_by_code(code, as_of=as_of)


def apply_plan_defaults(subscription: Optional[Dict[str, Any]], as_of: Optional[datetime] = None) -> Dict[str, Any]:
    source = deepcopy(subscription or {})
    plan = resolve_plan(source, as_of=as_of)

    amount = source.get("amount")
    if amount is None:
        amount = plan["subscription_amount"]

    merged = {
        **source,
        "platform_plan_code": source.get("platform_plan_code") or plan["plan_code"],
        "plan_name": source.get("plan_name") or plan["plan_name"],
        "billing_cycle": source.get("billing_cycle") or plan["billing_cycle"],
        "currency": source.get("currency") or plan["currency"],
        "amount": amount,
        "payment_mode": source.get("payment_mode") or plan["payment_mode"],
        "payment_fee_included": bool(source.get("payment_fee_included", plan["payment_fee_included"])),
        "checkout_fee_percent": float(source.get("checkout_fee_percent", plan["checkout_fee_percent"])),
        "included_tokens_monthly": int(source.get("included_tokens_monthly", plan["included_tokens_monthly"])),
        "token_overage_unit_price": float(source.get("token_overage_unit_price", plan["token_overage_unit_price"])),
        "accountant_payout_fee_percent": float(
            source.get("accountant_payout_fee_percent", plan["accountant_payout_fee_percent"])
        ),
        "ai_feature_prices": source.get("ai_feature_prices") or deepcopy(plan["ai_feature_prices"]),
        "catalog_rule_id": source.get("catalog_rule_id") or plan.get("id"),
        "catalog_effective_from": source.get("catalog_effective_from") or plan.get("effective_from"),
        "catalog_effective_from_brt": source.get("catalog_effective_from_brt") or plan.get("effective_from_brt"),
        "catalog_effective_tz": source.get("catalog_effective_tz") or plan.get("effective_tz") or str(TZ_BRT),
        "features_enabled": source.get("features_enabled") or deepcopy(plan.get("features_enabled") or []),
        "feature_limits": deepcopy(source.get("feature_limits") or plan.get("feature_limits") or {}),
        "note": source.get("note") or plan.get("note"),
    }

    return merged


def get_ai_feature_price(subscription: Optional[Dict[str, Any]], feature_code: str, as_of: Optional[datetime] = None) -> float:
    merged = apply_plan_defaults(subscription, as_of=as_of)
    prices = merged.get("ai_feature_prices")
    if not isinstance(prices, dict):
        return 0.0
    try:
        return float(prices.get(feature_code, 0.0))
    except Exception:
        return 0.0


get_billing_catalog = list_billing_catalog  # backwards-compat alias


def resolve_plan_pricing(tenant_id: str, as_of: Optional[datetime] = None) -> Dict[str, Any]:
    """Resolve plan pricing for a tenant. Stub — full implementation pending subscription lookup."""
    catalog = list_billing_catalog(as_of=as_of)
    starter = catalog.get("starter", {})
    return {
        "plan_code": "starter",
        "plan_name": starter.get("plan_name", "Starter"),
        "base_price": starter.get("base_price", 0),
        "billing_cycle": starter.get("billing_cycle", "monthly"),
        "ai_feature_prices": starter.get("ai_feature_prices", {}),
        "feature_bundle": starter.get("features", {}),
    }
