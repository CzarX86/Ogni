from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import asyncio
import base64
import hashlib
import hmac
import json
import os
import re
import time
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from firebase_admin import auth as firebase_auth, firestore as firebase_firestore
from pydantic import BaseModel, Field

from agno.agent import Agent
from app.services.ai_model_factory import create_ai_model
from app.services.auth import get_current_user, is_owner
from app.services.firebase import firebase_service
from app.services.orb_branding import load_orb_branding_config, save_orb_branding_config
from app.services.prompt_registry import (
    clear_prompt_override,
    clear_prompt_model_override,
    create_prompt_definition,
    get_prompt_default_input,
    get_prompt_bundle,
    get_prompt_preview,
    list_prompt_bundles,
    list_prompt_definitions,
    save_prompt_definition,
    save_prompt_model_override,
    save_prompt_override,
)
from app.services.ai_execution import run_sync_with_deadline
from app.services.approval_manager import approval_manager
from app.services.billing_catalog import (
    BILLING_MATRIX_COLLECTION,
    DEFAULT_PLAN_CODE,
    apply_plan_defaults,
    get_plan_by_code,
    list_billing_catalog,
    list_billing_matrix_versions,
    normalize_plan_code,
)
from app.services.feature_access import FEATURE_GRANTS_COLLECTION, resolve_feature_access
from app.services.whatsapp_errors import humanize_whatsapp_error
from app.services.whatsapp_qr import normalize_qr_payload
from app.services.whatsapp_service import whatsapp_service

router = APIRouter(prefix="/admin", tags=["admin"])

DEFAULT_UI_SETTINGS = {
    "themeMode": "soft-modern",
    "orbStyle": "liquid",
    "orbPosition": "navbar",
    "density": "comfortable",
    "sidebarCollapsed": False,
    "preferredPerspective": "psychologist",
}

ALLOWED_SUBSCRIPTION_STATUS = {"active", "trialing", "past_due", "canceled", "inactive"}
ACCOUNTANT_PROFILE_COLLECTION = "accountant_profiles"
ACCOUNTANT_LINK_COLLECTION = "psychologist_accountant_links"
ACCOUNTANT_LEADS_COLLECTION = "accountant_leads"
ONBOARDING_FAQ_COLLECTION = "onboarding_faq"
ONBOARDING_FAQ_STATUS_VALUES = {"active", "draft", "suggestion", "archived"}
AI_MODEL_PRICING_COLLECTION = "ai_model_pricing"
BILLING_MATRIX_AUDIT_LOG_LIMIT = 200
TZ_BRT = ZoneInfo("America/Sao_Paulo")

ONBOARDING_STEP_META: Dict[int, Dict[str, str]] = {
    1: {
        "title": "Boas-vindas",
        "guidance": "Objetivo do onboarding, tempo estimado e visão geral do fluxo.",
    },
    2: {
        "title": "Perfil Profissional",
        "guidance": "Dados de perfil, CRP, WhatsApp e apresentação (bio).",
    },
    3: {
        "title": "Disponibilidade da Agenda",
        "guidance": "Horários, duração padrão e status de disponibilidade na grade.",
    },
    4: {
        "title": "Modelo de IA",
        "guidance": "Escolha do modelo de IA e quando ajustar essa escolha.",
    },
    5: {
        "title": "Conexão com WhatsApp",
        "guidance": "Conexão opcional e benefícios operacionais da integração.",
    },
}


class SubscriptionStatusUpdate(BaseModel):
    status: str


class AccountantClaimsUpsertPayload(BaseModel):
    uid: Optional[str] = None
    email: Optional[str] = None
    display_name: Optional[str] = None
    psychologist_ids: List[str] = Field(default_factory=list)
    mode: str = "append"  # append | replace


class AccountantAssignmentPayload(BaseModel):
    psychologist_id: str
    accountant_uid: Optional[str] = None
    accountant_email: Optional[str] = None
    billing_model: str = "mensal"  # mensal | anual | avulso
    payout_amount: Optional[float] = None  # quanto o contador recebe da plataforma
    psychologist_charge_amount: Optional[float] = None  # quanto o psicólogo paga na plataforma
    relationship_cost_amount: Optional[float] = 0.0  # custos/taxas aplicadas ao contador
    additional_services: List[Dict[str, Any]] = Field(default_factory=list)
    status: str = "active"


class AccountantAssignmentUpdatePayload(BaseModel):
    billing_model: Optional[str] = None
    payout_amount: Optional[float] = None
    psychologist_charge_amount: Optional[float] = None
    relationship_cost_amount: Optional[float] = None
    additional_services: Optional[List[Dict[str, Any]]] = None
    status: Optional[str] = None


class AIPromptUpdatePayload(BaseModel):
    template: str = Field(..., min_length=1)
    notes: Optional[str] = None


class AIPromptComparePayload(BaseModel):
    template: Optional[str] = None
    input_text: Optional[str] = None
    model_ids: List[str] = Field(default_factory=list)


class AIPromptModelOverridePayload(BaseModel):
    model_id: Optional[str] = None


class AIPromptUsageEntryPayload(BaseModel):
    surface: Optional[str] = None
    screen: Optional[str] = None
    route: Optional[str] = None
    function: Optional[str] = None
    endpoint: Optional[str] = None
    file: Optional[str] = None
    notes: Optional[str] = None


class AIPromptDefinitionCreatePayload(BaseModel):
    id: str = Field(..., min_length=3, max_length=120)
    name: str = Field(..., min_length=1, max_length=180)
    group: str = Field(..., min_length=1, max_length=120)
    kind: str = Field(default="template", min_length=1, max_length=24)
    description: Optional[str] = Field(default=None, max_length=500)
    sort_order: int = Field(default=9999, ge=0, le=999999)
    placeholders: List[str] = Field(default_factory=list)
    sample_context: Dict[str, Any] = Field(default_factory=dict)
    default_template: str = Field(..., min_length=1)
    playground_default_input: Optional[str] = Field(default=None, max_length=4000)
    usage_map: List[AIPromptUsageEntryPayload] = Field(default_factory=list)


class AIPromptDefinitionUpdatePayload(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=180)
    group: Optional[str] = Field(default=None, min_length=1, max_length=120)
    kind: Optional[str] = Field(default=None, min_length=1, max_length=24)
    description: Optional[str] = Field(default=None, max_length=500)
    sort_order: Optional[int] = Field(default=None, ge=0, le=999999)
    placeholders: Optional[List[str]] = None
    sample_context: Optional[Dict[str, Any]] = None
    default_template: Optional[str] = Field(default=None, min_length=1)
    playground_default_input: Optional[str] = Field(default=None, max_length=4000)
    usage_map: Optional[List[AIPromptUsageEntryPayload]] = None
    auto_registered: Optional[bool] = None


class AdminOnboardingFaqCreatePayload(BaseModel):
    step: int = Field(..., ge=1, le=5)
    question: str = Field(..., min_length=3, max_length=500)
    answer: Optional[str] = Field(default="", max_length=4000)
    aliases: List[str] = Field(default_factory=list)
    status: str = Field(default="draft", min_length=3, max_length=20)
    order: Optional[int] = Field(default=None, ge=0, le=999999)
    title: Optional[str] = Field(default=None, max_length=160)
    guidance: Optional[str] = Field(default=None, max_length=500)
    source: Optional[str] = Field(default="manual", max_length=40)


class AdminOnboardingFaqUpdatePayload(BaseModel):
    step: Optional[int] = Field(default=None, ge=1, le=5)
    question: Optional[str] = Field(default=None, min_length=3, max_length=500)
    answer: Optional[str] = Field(default=None, max_length=4000)
    aliases: Optional[List[str]] = None
    status: Optional[str] = Field(default=None, min_length=3, max_length=20)
    order: Optional[int] = Field(default=None, ge=0, le=999999)
    title: Optional[str] = Field(default=None, max_length=160)
    guidance: Optional[str] = Field(default=None, max_length=500)
    source: Optional[str] = Field(default=None, max_length=40)


class AdminOnboardingFaqReorderEntryPayload(BaseModel):
    id: str = Field(..., min_length=3, max_length=120)
    step: int = Field(..., ge=1, le=5)
    order: int = Field(..., ge=0, le=999999)


class AdminOnboardingFaqReorderPayload(BaseModel):
    items: List[AdminOnboardingFaqReorderEntryPayload] = Field(default_factory=list)


class AdminOnboardingFaqBrainstormPayload(BaseModel):
    step: int = Field(..., ge=1, le=5)
    count: int = Field(default=5, ge=1, le=20)
    goal: Optional[str] = Field(default="", max_length=1000)
    existing_questions: List[str] = Field(default_factory=list)
    model_id: Optional[str] = Field(default=None, max_length=80)


class AdminAIModelPricingCreatePayload(BaseModel):
    model_id: str = Field(..., min_length=2, max_length=120)
    effective_from: str = Field(..., min_length=10, max_length=40)
    input_usd_per_1k: float = Field(..., ge=0.0, le=1000.0)
    output_usd_per_1k: float = Field(..., ge=0.0, le=1000.0)
    note: Optional[str] = Field(default=None, max_length=500)


class AdminAIModelPricingUpdatePayload(BaseModel):
    effective_from: Optional[str] = Field(default=None, min_length=10, max_length=40)
    input_usd_per_1k: Optional[float] = Field(default=None, ge=0.0, le=1000.0)
    output_usd_per_1k: Optional[float] = Field(default=None, ge=0.0, le=1000.0)
    note: Optional[str] = Field(default=None, max_length=500)


class AdminBillingMatrixVersionCreatePayload(BaseModel):
    plan_code: str = Field(..., min_length=2, max_length=40)
    effective_from: str = Field(..., min_length=10, max_length=40)
    plan_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    subscription_amount: float = Field(..., ge=0.0, le=1000000.0)
    billing_cycle: str = Field(default="monthly", min_length=4, max_length=20)
    currency: str = Field(default="BRL", min_length=3, max_length=10)
    payment_mode: str = Field(default="mock", min_length=2, max_length=24)
    payment_fee_included: bool = Field(default=False)
    checkout_fee_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    included_tokens_monthly: int = Field(default=0, ge=0, le=10_000_000_000)
    token_overage_unit_price: float = Field(default=0.0, ge=0.0, le=1000.0)
    accountant_payout_fee_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    ai_feature_prices: Dict[str, float] = Field(default_factory=dict)
    features_enabled: List[str] = Field(default_factory=list)
    feature_limits: Dict[str, float | None] = Field(default_factory=dict)
    note: Optional[str] = Field(default=None, max_length=500)
    note: Optional[str] = Field(default=None, max_length=500)


class AdminBillingMatrixVersionUpdatePayload(BaseModel):
    effective_from: Optional[str] = Field(default=None, min_length=10, max_length=40)
    plan_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    subscription_amount: Optional[float] = Field(default=None, ge=0.0, le=1000000.0)
    billing_cycle: Optional[str] = Field(default=None, min_length=4, max_length=20)
    currency: Optional[str] = Field(default=None, min_length=3, max_length=10)
    payment_mode: Optional[str] = Field(default=None, min_length=2, max_length=24)
    payment_fee_included: Optional[bool] = Field(default=None)
    checkout_fee_percent: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    included_tokens_monthly: Optional[int] = Field(default=None, ge=0, le=10_000_000_000)
    token_overage_unit_price: Optional[float] = Field(default=None, ge=0.0, le=1000.0)
    accountant_payout_fee_percent: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    ai_feature_prices: Optional[Dict[str, float]] = None
    features_enabled: Optional[List[str]] = None
    feature_limits: Optional[Dict[str, float | None]] = None
    note: Optional[str] = Field(default=None, max_length=500)


class FeatureGrantCreatePayload(BaseModel):
    user_id: str = Field(..., min_length=3, max_length=200)
    tenant_id: str = Field(..., min_length=3, max_length=200)
    feature_code: str = Field(..., min_length=2, max_length=120)
    grant_type: str = Field(..., pattern="^(allow|limit)$")
    limit_value: Optional[float] = Field(default=None, ge=0.0, le=1_000_000_000.0)
    expires_at: Optional[str] = Field(default=None, max_length=40)


class FeatureGrantUpdatePayload(BaseModel):
    grant_type: Optional[str] = Field(default=None, pattern="^(allow|limit)$")
    limit_value: Optional[float] = Field(default=None, ge=0.0, le=1_000_000_000.0)
    expires_at: Optional[str] = Field(default=None, max_length=40)
    note: Optional[str] = Field(default=None, max_length=500)


class HLApprovalDecisionPayload(BaseModel):
    decision: str = Field(..., pattern="^(approved|rejected)$")
    decision_note: Optional[str] = Field(default=None, max_length=1200)


def _ensure_owner(owner: bool) -> None:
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


def _encode_cursor(payload: Dict[str, Any]) -> str:
    serialized = json.dumps(payload, ensure_ascii=True, separators=(",", ":"))
    return base64.urlsafe_b64encode(serialized.encode("utf-8")).decode("utf-8")


def _decode_cursor(value: Optional[str]) -> Optional[Dict[str, Any]]:
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        decoded = base64.urlsafe_b64decode(raw.encode("utf-8")).decode("utf-8")
        payload = json.loads(decoded)
        return payload if isinstance(payload, dict) else None
    except Exception:
        return None


def _build_next_cursor(*, item: Dict[str, Any], timestamp_field: str) -> Optional[str]:
    raw_ts = item.get(timestamp_field)
    normalized_ts = _to_iso(raw_ts)
    cursor_id = str(item.get("id") or "").strip()
    if not normalized_ts or not cursor_id:
        return None
    return _encode_cursor({"ts": normalized_ts, "id": cursor_id})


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


def _monthly_subscription_amount(subscription: Dict[str, Any]) -> float:
    amount = _coerce_float(subscription.get("amount"), 0.0)
    cycle = str(subscription.get("billing_cycle") or "monthly").strip().lower()
    if cycle == "yearly":
        return amount / 12.0
    return amount


def _shift_month_start(base: datetime, delta_months: int) -> datetime:
    month_index = (base.month - 1) + delta_months
    year = base.year + (month_index // 12)
    month = (month_index % 12) + 1
    return datetime(year, month, 1)


def _month_key(dt: datetime) -> str:
    return f"{dt.year:04d}-{dt.month:02d}"


def _month_label(month_key: str) -> str:
    year = int(month_key[:4])
    month = int(month_key[5:7])
    return f"{month:02d}/{year}"


def _get_psychologist_data(psychologist_id: str) -> Dict[str, Any]:
    doc_ref = firebase_service.db.collection("psychologists").document(psychologist_id)
    doc = doc_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Psicólogo não encontrado.")
    return doc.to_dict() or {}


def _auth_whatsapp_instance_name() -> str:
    return os.getenv("AUTH_WHATSAPP_INSTANCE_NAME", "").strip()


def _supported_prompt_models() -> List[Dict[str, Any]]:
    return [
        {
            "id": "gpt-4o-mini",
            "label": "OpenAI GPT-4o Mini",
            "provider": "openai",
            "api_key_env": "OPENAI_API_KEY",
        },
        {
            "id": "gpt-4o",
            "label": "OpenAI GPT-4o",
            "provider": "openai",
            "api_key_env": "OPENAI_API_KEY",
        },
        {
            "id": "deepseek-chat",
            "label": "DeepSeek Chat",
            "provider": "deepseek",
            "api_key_env": "DEEPSEEK_API_KEY",
        },
    ]


def _model_metadata() -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for entry in _supported_prompt_models():
        api_key_env = str(entry["api_key_env"])
        is_available = bool(str(os.getenv(api_key_env, "")).strip())
        items.append(
            {
                "id": str(entry["id"]),
                "label": str(entry["label"]),
                "provider": str(entry["provider"]),
                "available": is_available,
                "availability_reason": None if is_available else f"Variável {api_key_env} não configurada.",
            }
        )
    return items


def _normalize_model_id_for_pricing(model_id: str) -> str:
    normalized = str(model_id or "").strip().lower()
    if "/" in normalized:
        normalized = normalized.split("/")[-1].strip()
    return normalized


def _normalize_pricing_effective_from(raw: str) -> datetime:
    parsed = _coerce_datetime(raw)
    if parsed is None:
        raise HTTPException(
            status_code=400,
            detail="effective_from inválido. Use data ISO (ex.: 2026-02-11 ou 2026-02-11T00:00:00Z).",
        )
    return parsed


def _normalize_billing_cycle(value: str) -> str:
    normalized = str(value or "monthly").strip().lower()
    if normalized in {"mensal", "monthly"}:
        return "monthly"
    if normalized in {"anual", "annual", "yearly"}:
        return "yearly"
    raise HTTPException(status_code=400, detail="billing_cycle inválido. Use monthly/yearly (ou mensal/anual).")


def _normalize_currency(value: str) -> str:
    normalized = str(value or "BRL").strip().upper()
    if len(normalized) < 3 or len(normalized) > 10:
        raise HTTPException(status_code=400, detail="currency inválido.")
    return normalized


def _normalize_payment_mode(value: str) -> str:
    normalized = str(value or "mock").strip().lower()
    if not normalized:
        return "mock"
    if not re.match(r"^[a-z0-9_-]{2,24}$", normalized):
        raise HTTPException(status_code=400, detail="payment_mode inválido.")
    return normalized


def _normalize_ai_feature_prices_map(values: Dict[str, Any]) -> Dict[str, float]:
    normalized_prices: Dict[str, float] = {}
    for key, value in (values or {}).items():
        feature_code = str(key or "").strip()
        if not feature_code:
            continue
        parsed_value = _coerce_float(value, 0.0)
        if parsed_value < 0:
            raise HTTPException(status_code=400, detail=f"ai_feature_prices[{feature_code}] não pode ser negativo.")
        normalized_prices[feature_code] = parsed_value
    return normalized_prices


def _build_billing_matrix_doc_id(plan_code: str, effective_from: datetime) -> str:
    source = f"{plan_code}|{effective_from.isoformat()}"
    digest = hashlib.sha1(source.encode("utf-8")).hexdigest()[:12]
    return f"{plan_code.replace('-', '_')}__{digest}"


def _is_locked_billing_matrix_version(effective_from: datetime, now: datetime) -> bool:
    # Immutable once it is effective to preserve historical pricing.
    return effective_from <= now


def _list_billing_matrix_audit_entries(limit: int = 80) -> List[Dict[str, Any]]:
    docs = firebase_service.db.collection("audit_logs").where("collection", "==", BILLING_MATRIX_COLLECTION).stream()
    items: List[Dict[str, Any]] = []
    for doc in docs:
        data = doc.to_dict() or {}
        items.append(
            {
                "id": data.get("id") or doc.id,
                "action": data.get("action"),
                "collection": data.get("collection"),
                "doc_id": data.get("doc_id"),
                "user_id": data.get("user_id"),
                "tenant_id": data.get("tenant_id"),
                "timestamp": _to_iso(data.get("timestamp")),
                "created_at": _to_iso(data.get("created_at")),
                "previous_state": data.get("previous_state"),
                "new_state": data.get("new_state"),
            }
        )
    items.sort(
        key=lambda item: _coerce_datetime(item.get("timestamp")) or datetime.min,
        reverse=True,
    )
    return items[: max(1, min(limit, BILLING_MATRIX_AUDIT_LOG_LIMIT))]


def _tomorrow_brt_midnight_utc() -> datetime:
    now_brt = datetime.now(TZ_BRT)
    tomorrow_date = now_brt.date().fromordinal(now_brt.date().toordinal() + 1)
    brt_midnight = datetime(tomorrow_date.year, tomorrow_date.month, tomorrow_date.day, 0, 0, tzinfo=TZ_BRT)
    return brt_midnight.astimezone(timezone.utc).replace(tzinfo=None)


def _normalize_features_enabled(values: Optional[List[Any]]) -> List[str]:
    cleaned: List[str] = []
    for value in values or []:
        if not isinstance(value, str):
            continue
        name = value.strip()
        if name and name not in cleaned:
            cleaned.append(name)
    return cleaned


def _normalize_feature_limits(values: Optional[Dict[str, Any]]) -> Dict[str, float | None]:
    limits: Dict[str, float | None] = {}
    if not values:
        return limits
    for key, value in values.items():
        code = str(key or "").strip()
        if not code:
            continue
        if value is None:
            limits[code] = None
            continue
        try:
            parsed = float(value)
        except Exception:
            continue
        if parsed < 0:
            parsed = 0.0
        limits[code] = parsed
    return limits


def _feature_grant_doc_to_payload(doc: Any) -> Dict[str, Any]:
    data = doc.to_dict() or {}
    expires_at = _coerce_datetime(data.get("expires_at"))
    return {
        "id": data.get("id") or doc.id,
        "user_id": data.get("user_id"),
        "tenant_id": data.get("tenant_id"),
        "feature_code": data.get("feature_code"),
        "grant_type": data.get("grant_type"),
        "limit_value": data.get("limit_value"),
        "expires_at": expires_at.isoformat() if expires_at else None,
        "granted_by": data.get("granted_by"),
        "created_at": _to_iso(data.get("created_at")),
        "updated_at": _to_iso(data.get("updated_at")),
    }


def _resolve_plan_for_tenant(tenant_id: str, as_of: datetime) -> Dict[str, Any]:
    doc = firebase_service.db.collection("psychologists").document(tenant_id).get()
    subscription = {}
    if doc.exists:
        data = doc.to_dict() or {}
        subscription = data.get("subscription") if isinstance(data.get("subscription"), dict) else {}
    return apply_plan_defaults(subscription, as_of=as_of)


def _ai_pricing_doc_to_payload(doc: Any) -> Dict[str, Any]:
    data = doc.to_dict() or {}
    effective_from = _coerce_datetime(data.get("effective_from"))
    if effective_from is None:
        effective_from = datetime.utcnow()

    return {
        "id": data.get("id") or doc.id,
        "model_id": _normalize_model_id_for_pricing(str(data.get("model_id") or data.get("model") or "")),
        "effective_from": effective_from.isoformat(),
        "input_usd_per_1k": _coerce_float(data.get("input_usd_per_1k"), 0.0),
        "output_usd_per_1k": _coerce_float(data.get("output_usd_per_1k"), 0.0),
        "note": str(data.get("note") or "").strip() or None,
        "created_by": data.get("created_by"),
        "updated_by": data.get("updated_by"),
        "created_at": _to_iso(data.get("created_at")),
        "updated_at": _to_iso(data.get("updated_at")),
    }


def _list_ai_pricing_rules(model_id: Optional[str] = None) -> List[Dict[str, Any]]:
    docs = firebase_service.db.collection(AI_MODEL_PRICING_COLLECTION).stream()
    normalized_filter = _normalize_model_id_for_pricing(model_id) if model_id else ""
    items: List[Dict[str, Any]] = []
    for doc in docs:
        payload = _ai_pricing_doc_to_payload(doc)
        if not payload["model_id"] or not payload["effective_from"]:
            continue
        if normalized_filter and payload["model_id"] != normalized_filter:
            continue
        items.append(payload)
    items.sort(
        key=lambda item: (
            item["model_id"],
            _coerce_datetime(item.get("effective_from")) or datetime.min,
            item.get("id") or "",
        ),
        reverse=True,
    )
    return items


def _safe_onboarding_step(value: int) -> int:
    if value < 1:
        return 1
    if value > 5:
        return 5
    return value


def _normalize_faq_status(value: Optional[str]) -> str:
    normalized = (value or "draft").strip().lower()
    if normalized not in ONBOARDING_FAQ_STATUS_VALUES:
        raise ValueError("Status inválido. Use active, draft, suggestion ou archived.")
    return normalized


def _normalize_faq_text(value: str) -> str:
    text = (value or "").strip().lower()
    text = re.sub(r"[\s\W_]+", " ", text)
    return text.strip()


def _normalize_aliases(values: Optional[List[Any]]) -> List[str]:
    if values is None:
        return []
    aliases = _normalize_string_list(values)
    unique: List[str] = []
    for alias in aliases:
        if alias not in unique:
            unique.append(alias)
    return unique


def _default_onboarding_meta(step: int) -> Dict[str, str]:
    safe_step = _safe_onboarding_step(step)
    return ONBOARDING_STEP_META.get(safe_step) or ONBOARDING_STEP_META[1]


def _faq_order_for_new_item(step: int) -> int:
    safe_step = _safe_onboarding_step(step)
    docs = firebase_service.db.collection(ONBOARDING_FAQ_COLLECTION).where("step", "==", safe_step).stream()
    max_order = 0
    for doc in docs:
        data = doc.to_dict() or {}
        if str(data.get("status", "")).strip().lower() == "archived":
            continue
        try:
            max_order = max(max_order, int(data.get("order", 0)))
        except Exception:
            continue
    return max_order + 10


def _faq_doc_to_payload(doc: Any) -> Dict[str, Any]:
    data = doc.to_dict() or {}
    step = _safe_onboarding_step(int(data.get("step") or 1))
    status = str(data.get("status") or "draft").strip().lower()
    if status not in ONBOARDING_FAQ_STATUS_VALUES:
        status = "draft"

    aliases = _normalize_aliases(data.get("aliases") if isinstance(data.get("aliases"), list) else [])
    meta = _default_onboarding_meta(step)
    title = str(data.get("title") or "").strip() or meta["title"]
    guidance = str(data.get("guidance") or "").strip() or meta["guidance"]

    return {
        "id": data.get("id") or doc.id,
        "step": step,
        "order": int(data.get("order") or 0),
        "status": status,
        "question": str(data.get("question") or "").strip(),
        "answer": str(data.get("answer") or "").strip(),
        "aliases": aliases,
        "title": title,
        "guidance": guidance,
        "source": str(data.get("source") or "manual").strip() or "manual",
        "normalized_question": str(data.get("normalized_question") or "").strip(),
        "hit_count": int(data.get("hit_count") or 0),
        "created_by": data.get("created_by"),
        "updated_by": data.get("updated_by"),
        "first_seen_at": _to_iso(data.get("first_seen_at")),
        "last_seen_at": _to_iso(data.get("last_seen_at")),
        "created_at": _to_iso(data.get("created_at")),
        "updated_at": _to_iso(data.get("updated_at")),
    }


def _list_onboarding_faq_items(include_archived: bool = True) -> List[Dict[str, Any]]:
    docs = firebase_service.db.collection(ONBOARDING_FAQ_COLLECTION).stream()
    items: List[Dict[str, Any]] = []
    for doc in docs:
        payload = _faq_doc_to_payload(doc)
        if not include_archived and payload["status"] == "archived":
            continue
        if not payload["question"]:
            continue
        items.append(payload)

    items.sort(key=lambda item: (item["step"], item["order"], item["question"].lower(), item["id"]))
    return items


def _group_onboarding_faq_items(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    grouped: List[Dict[str, Any]] = []
    for step in range(1, 6):
        step_items = [item for item in items if item["step"] == step]
        meta = _default_onboarding_meta(step)
        if step_items:
            title = next((item["title"] for item in step_items if item.get("title")), meta["title"])
            guidance = next((item["guidance"] for item in step_items if item.get("guidance")), meta["guidance"])
        else:
            title = meta["title"]
            guidance = meta["guidance"]
        grouped.append(
            {
                "step": step,
                "title": title,
                "guidance": guidance,
                "items": step_items,
                "counts": {
                    "total": len(step_items),
                    "active": len([item for item in step_items if item["status"] == "active"]),
                    "draft": len([item for item in step_items if item["status"] == "draft"]),
                    "suggestion": len([item for item in step_items if item["status"] == "suggestion"]),
                    "archived": len([item for item in step_items if item["status"] == "archived"]),
                },
            }
        )
    return grouped


def _extract_json_array(raw: str) -> List[Dict[str, Any]]:
    text = str(raw or "").strip()
    if not text:
        return []

    # Prefer fenced json block when present.
    fenced_match = re.search(r"```json\s*(\[.*?\])\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    candidate = fenced_match.group(1).strip() if fenced_match else text

    try:
        parsed = json.loads(candidate)
    except Exception:
        array_match = re.search(r"(\[.*\])", text, flags=re.DOTALL)
        if not array_match:
            return []
        try:
            parsed = json.loads(array_match.group(1))
        except Exception:
            return []

    if not isinstance(parsed, list):
        return []

    suggestions: List[Dict[str, Any]] = []
    for item in parsed:
        if not isinstance(item, dict):
            continue
        question = str(item.get("question") or "").strip()
        answer = str(item.get("answer") or "").strip()
        if not question:
            continue
        suggestions.append({"question": question, "answer": answer})
    return suggestions


async def _run_prompt_comparison_case(model_id: str, template: str, input_text: str) -> Dict[str, Any]:
    started = time.perf_counter()
    try:
        provider, model = create_ai_model(model_id=model_id)
        agent = Agent(
            model=model,
            description="Prompt playground evaluator.",
            instructions=[template],
            markdown=False,
        )
        response = await run_sync_with_deadline(
            operation="Admin.prompt_compare",
            fn=agent.run,
            args=(input_text,),
        )
        usage = getattr(response, "usage", None)
        input_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
        output_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
        return {
            "model_id": model_id,
            "provider": provider,
            "ok": True,
            "output": str(getattr(response, "content", "") or "").strip(),
            "error": None,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
        }
    except Exception as exc:
        provider = "deepseek" if "deepseek" in model_id.lower() else "openai"
        return {
            "model_id": model_id,
            "provider": provider,
            "ok": False,
            "output": "",
            "error": str(exc),
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
        }


def _is_not_found(result: Dict[str, Any]) -> bool:
    return result.get("status_code") == 404


def _is_already_exists(result: Dict[str, Any]) -> bool:
    message = str(result.get("error", "")).lower()
    return ("already" in message and "exist" in message) or result.get("status_code") == 409

def _build_psychologist_summary(doc: Any) -> Dict[str, Any]:
    data = doc.to_dict() or {}
    settings = data.get("settings") or {}
    subscription = data.get("subscription") or {}
    subscription_status = (subscription.get("status") or "inactive").lower()
    setup_completed = bool(data.get("setup_completed"))

    requires_support = (not setup_completed) or subscription_status in {"inactive", "past_due", "canceled"}

    return {
        "id": data.get("id") or doc.id,
        "name": data.get("name") or "Sem nome",
        "email": data.get("email") or "",
        "crp": data.get("crp") or "",
        "setup_completed": setup_completed,
        "ai_model": settings.get("ai_model") or "gpt-4o-mini",
        "subscription_status": subscription_status,
        "subscription_plan": subscription.get("plan_name") or "Plano Professional",
        "updated_at": _to_iso(data.get("updated_at")),
        "created_at": _to_iso(data.get("created_at")),
        "requires_support": requires_support,
    }


def _normalize_string_list(values: List[Any]) -> List[str]:
    cleaned: List[str] = []
    for value in values:
        if not isinstance(value, str):
            continue
        normalized = value.strip()
        if normalized and normalized not in cleaned:
            cleaned.append(normalized)
    return cleaned


def _normalize_money(value: Any, default: float = 0.0) -> float:
    try:
        normalized = float(value)
        return normalized
    except Exception:
        return float(default)


def _normalize_assignment_status(value: Any) -> str:
    normalized = str(value or "active").strip().lower()
    if normalized not in {"active", "inactive", "paused"}:
        return "active"
    return normalized


def _normalize_additional_services(values: List[Any]) -> List[Dict[str, Any]]:
    normalized_services: List[Dict[str, Any]] = []
    for item in values or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or item.get("label") or "").strip()
        if not name:
            continue
        billing_type = str(item.get("billing_type") or "monthly").strip().lower()
        if billing_type not in {"monthly", "oneoff", "annual"}:
            billing_type = "monthly"
        amount = _normalize_money(item.get("amount"), 0.0)
        if amount < 0:
            amount = 0.0
        service_payload = {
            "name": name,
            "amount": amount,
            "billing_type": billing_type,
            "billing_month": item.get("billing_month"),
            "billing_year": item.get("billing_year"),
            "notes": str(item.get("notes") or "").strip() or None,
        }
        normalized_services.append(service_payload)
    return normalized_services


def _extract_claim_roles(claims: Dict[str, Any]) -> List[str]:
    roles: List[Any] = []
    if isinstance(claims.get("roles"), list):
        roles.extend(claims.get("roles") or [])
    elif isinstance(claims.get("roles"), str):
        roles.append(claims.get("roles"))

    if isinstance(claims.get("role"), str):
        roles.append(claims.get("role"))

    normalized = []
    for role in roles:
        if not isinstance(role, str):
            continue
        role_name = role.strip().lower()
        if role_name and role_name not in normalized:
            normalized.append(role_name)
    return normalized


def _resolve_auth_user(uid: Optional[str] = None, email: Optional[str] = None):
    normalized_uid = (uid or "").strip()
    normalized_email = (email or "").strip().lower()
    if not normalized_uid and not normalized_email:
        raise HTTPException(status_code=400, detail="Informe uid ou email do contador.")

    if normalized_uid:
        try:
            return firebase_auth.get_user(normalized_uid)
        except firebase_auth.UserNotFoundError:
            raise HTTPException(status_code=404, detail="Usuário não encontrado pelo uid informado.")

    try:
        return firebase_auth.get_user_by_email(normalized_email)
    except firebase_auth.UserNotFoundError:
        raise HTTPException(status_code=404, detail="Usuário não encontrado pelo e-mail informado.")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Não foi possível localizar usuário pelo e-mail: {exc}")


def _get_claim_psychologist_ids(claims: Dict[str, Any]) -> List[str]:
    values: List[Any] = []
    if isinstance(claims.get("psychologist_ids"), list):
        values.extend(claims.get("psychologist_ids") or [])
    if isinstance(claims.get("psychologist_id"), str):
        values.append(claims.get("psychologist_id"))
    if isinstance(claims.get("tenant_id"), str):
        values.append(claims.get("tenant_id"))
    return _normalize_string_list(values)


def _build_accountant_claims(existing_claims: Optional[Dict[str, Any]], psychologist_ids: List[str], mode: str = "append") -> Dict[str, Any]:
    claims = dict(existing_claims or {})
    roles = _extract_claim_roles(claims)
    if "accountant" not in roles:
        roles.append("accountant")

    incoming_ids = _normalize_string_list(psychologist_ids)
    existing_ids = _get_claim_psychologist_ids(claims)

    if mode == "replace":
        target_ids = incoming_ids
    else:
        target_ids = existing_ids[:]
        for psychologist_id in incoming_ids:
            if psychologist_id not in target_ids:
                target_ids.append(psychologist_id)

    claims["roles"] = roles
    claims.pop("role", None)

    if target_ids:
        claims["psychologist_ids"] = target_ids
        claims["psychologist_id"] = target_ids[0]
    else:
        claims.pop("psychologist_ids", None)
        claims.pop("psychologist_id", None)

    return claims


def _remove_psychologist_from_claims(existing_claims: Optional[Dict[str, Any]], psychologist_id: str) -> Dict[str, Any]:
    claims = dict(existing_claims or {})
    current_ids = _get_claim_psychologist_ids(claims)
    next_ids = [item for item in current_ids if item != psychologist_id]
    claims["roles"] = _extract_claim_roles(claims) or ["accountant"]
    claims.pop("role", None)

    if next_ids:
        claims["psychologist_ids"] = next_ids
        claims["psychologist_id"] = next_ids[0]
    else:
        claims.pop("psychologist_ids", None)
        claims.pop("psychologist_id", None)
    return claims


def _upsert_accountant_profile_from_auth(user_record: Any) -> Dict[str, Any]:
    uid = user_record.uid
    now = datetime.utcnow()
    existing = firebase_service.db.collection(ACCOUNTANT_PROFILE_COLLECTION).document(uid).get()
    previous_data = existing.to_dict() if existing.exists else {}
    custom_claims = user_record.custom_claims or {}
    profile = {
        "id": uid,
        "uid": uid,
        "email": user_record.email,
        "display_name": user_record.display_name or previous_data.get("display_name"),
        "phone_number": user_record.phone_number or previous_data.get("phone_number"),
        "roles": _extract_claim_roles(custom_claims),
        "psychologist_ids": _get_claim_psychologist_ids(custom_claims),
        "disabled": bool(user_record.disabled),
        "updated_at": now,
        "created_at": previous_data.get("created_at") or now,
    }
    firebase_service.db.collection(ACCOUNTANT_PROFILE_COLLECTION).document(uid).set(profile, merge=True)
    return profile


def _latest_accountant_lead_by_email(email: Optional[str]) -> Optional[Dict[str, Any]]:
    normalized_email = str(email or "").strip().lower()
    if not normalized_email:
        return None
    docs = firebase_service.db.collection(ACCOUNTANT_LEADS_COLLECTION).where("email", "==", normalized_email).stream()
    leads = [doc.to_dict() or {} for doc in docs]
    if not leads:
        return None
    leads.sort(
        key=lambda item: _coerce_datetime(item.get("updated_at")) or _coerce_datetime(item.get("created_at")) or datetime.min,
        reverse=True,
    )
    return leads[0]


@router.get("/overview")
async def get_admin_overview(owner: bool = Depends(is_owner)):
    _ensure_owner(owner)

    psychologists_docs = list(firebase_service.db.collection("psychologists").stream())
    feedback_docs = list(firebase_service.db.collection("chat_feedback").stream())

    total_psychologists = len(psychologists_docs)
    setup_pending = 0
    active_subscriptions = 0
    trialing_subscriptions = 0
    support_pending = 0

    for doc in psychologists_docs:
        item = doc.to_dict() or {}
        setup_completed = bool(item.get("setup_completed"))
        subscription = item.get("subscription") or {}
        subscription_status = (subscription.get("status") or "inactive").lower()

        if not setup_completed:
            setup_pending += 1
        if subscription_status == "active":
            active_subscriptions += 1
        if subscription_status == "trialing":
            trialing_subscriptions += 1
        if (not setup_completed) or subscription_status in {"inactive", "past_due", "canceled"}:
            support_pending += 1

    feedback_pending = 0
    for doc in feedback_docs:
        item = doc.to_dict() or {}
        status = item.get("status") or "pending_curation"
        if status == "pending_curation":
            feedback_pending += 1

    return {
        "total_psychologists": total_psychologists,
        "setup_pending": setup_pending,
        "active_subscriptions": active_subscriptions,
        "trialing_subscriptions": trialing_subscriptions,
        "support_pending": support_pending,
        "feedback_pending": feedback_pending,
        "feedback_total": len(feedback_docs),
        "generated_at": datetime.utcnow().isoformat(),
    }


@router.get("/ai/insights")
async def get_admin_ai_insights(
    days: int = Query(default=30, ge=1, le=180),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)

    now = datetime.utcnow()
    window_start = now - timedelta(days=days)
    trend_days = min(days, 14)
    trend_start = now - timedelta(days=trend_days - 1)

    docs = list(firebase_service.db.collection("ai_usage_logs").stream())

    model_map: Dict[str, Dict[str, Any]] = {}
    feature_map: Dict[str, Dict[str, Any]] = {}
    automation_map: Dict[str, Dict[str, Any]] = {}
    call_type_map: Dict[str, Dict[str, Any]] = {}
    tenant_ids: set[str] = set()
    daily_trend_map: Dict[str, Dict[str, Any]] = {}

    for index in range(trend_days):
        bucket_day = (trend_start + timedelta(days=index)).date()
        day_key = bucket_day.isoformat()
        daily_trend_map[day_key] = {
            "date": day_key,
            "calls": 0,
            "tokens": 0,
            "cost_usd": 0.0,
        }

    totals = {
        "calls": 0,
        "tokens": 0,
        "cost_usd": 0.0,
        "cost_brl": 0.0,
        "automations_calls": 0,
    }

    for doc in docs:
        data = doc.to_dict() or {}
        timestamp = _coerce_datetime(data.get("timestamp")) or _coerce_datetime(data.get("created_at"))
        if not timestamp or timestamp < window_start:
            continue

        total_tokens = int(data.get("total_tokens") or 0)
        if total_tokens <= 0:
            input_tokens = int(data.get("input_tokens") or 0)
            output_tokens = int(data.get("output_tokens") or 0)
            total_tokens = max(0, input_tokens + output_tokens)

        cost_usd = _coerce_float(data.get("estimated_cost_usd"), 0.0)
        cost_brl = _coerce_float(data.get("estimated_cost_brl"), 0.0)
        model_id = str(data.get("model") or "unknown").strip().lower() or "unknown"
        call_type = str(data.get("call_type") or "chat").strip().lower() or "chat"
        feature_id = str(
            data.get("function_name")
            or data.get("context_type")
            or data.get("agent_name")
            or "feature_desconhecida"
        ).strip()
        tenant_id = str(data.get("tenant_id") or "").strip()

        totals["calls"] += 1
        totals["tokens"] += total_tokens
        totals["cost_usd"] += cost_usd
        totals["cost_brl"] += cost_brl
        if tenant_id:
            tenant_ids.add(tenant_id)

        model_row = model_map.get(model_id)
        if not model_row:
            model_row = {
                "model": model_id,
                "calls": 0,
                "tokens": 0,
                "cost_usd": 0.0,
            }
            model_map[model_id] = model_row
        model_row["calls"] += 1
        model_row["tokens"] += total_tokens
        model_row["cost_usd"] += cost_usd

        feature_row = feature_map.get(feature_id)
        if not feature_row:
            feature_row = {
                "feature": feature_id,
                "calls": 0,
                "tokens": 0,
            }
            feature_map[feature_id] = feature_row
        feature_row["calls"] += 1
        feature_row["tokens"] += total_tokens

        call_type_row = call_type_map.get(call_type)
        if not call_type_row:
            call_type_row = {
                "type": call_type,
                "calls": 0,
            }
            call_type_map[call_type] = call_type_row
        call_type_row["calls"] += 1

        if call_type in {"user_automation", "background"}:
            totals["automations_calls"] += 1
            automation_row = automation_map.get(feature_id)
            if not automation_row:
                automation_row = {
                    "name": feature_id,
                    "calls": 0,
                    "tokens": 0,
                }
                automation_map[feature_id] = automation_row
            automation_row["calls"] += 1
            automation_row["tokens"] += total_tokens

        day_key = timestamp.date().isoformat()
        if day_key in daily_trend_map:
            daily_trend_map[day_key]["calls"] += 1
            daily_trend_map[day_key]["tokens"] += total_tokens
            daily_trend_map[day_key]["cost_usd"] += cost_usd

    models = sorted(model_map.values(), key=lambda item: (item["tokens"], item["calls"]), reverse=True)
    features = sorted(feature_map.values(), key=lambda item: (item["calls"], item["tokens"]), reverse=True)
    automations = sorted(automation_map.values(), key=lambda item: (item["calls"], item["tokens"]), reverse=True)
    call_types = sorted(call_type_map.values(), key=lambda item: item["calls"], reverse=True)
    daily_trend = sorted(daily_trend_map.values(), key=lambda item: item["date"])

    total_calls = max(1, totals["calls"])
    for row in models:
        row["share_pct"] = round((row["calls"] / total_calls) * 100, 2)
        row["cost_usd"] = round(float(row["cost_usd"]), 6)
    for row in features:
        row["share_pct"] = round((row["calls"] / total_calls) * 100, 2)
    for row in call_types:
        row["share_pct"] = round((row["calls"] / total_calls) * 100, 2)
    for row in automations:
        row["share_pct"] = round((row["calls"] / total_calls) * 100, 2)
    for row in daily_trend:
        row["cost_usd"] = round(float(row["cost_usd"]), 6)

    risk_flags: List[Dict[str, Any]] = []
    if models:
        top_model = models[0]
        if float(top_model.get("share_pct", 0.0)) >= 75.0:
            risk_flags.append({
                "id": "model_concentration",
                "severity": "warning",
                "title": "Alta concentração em um único modelo",
                "detail": f"{top_model['model']} representa {top_model['share_pct']}% das chamadas no período.",
            })

    if totals["calls"] > 0:
        automation_ratio = (totals["automations_calls"] / totals["calls"]) * 100
        if automation_ratio >= 65:
            risk_flags.append({
                "id": "automation_pressure",
                "severity": "info",
                "title": "Automação com participação elevada",
                "detail": f"{automation_ratio:.1f}% das chamadas vieram de fluxos automáticos/background.",
            })

    recent_24h_tokens = 0
    previous_days_tokens = 0
    cutoff_24h = now - timedelta(hours=24)
    for doc in docs:
        data = doc.to_dict() or {}
        timestamp = _coerce_datetime(data.get("timestamp")) or _coerce_datetime(data.get("created_at"))
        if not timestamp or timestamp < window_start:
            continue
        total_tokens = int(data.get("total_tokens") or 0)
        if total_tokens <= 0:
            total_tokens = int(data.get("input_tokens") or 0) + int(data.get("output_tokens") or 0)
        if timestamp >= cutoff_24h:
            recent_24h_tokens += max(0, total_tokens)
        else:
            previous_days_tokens += max(0, total_tokens)

    if days > 1:
        baseline_days = max(1, days - 1)
        baseline_avg = previous_days_tokens / baseline_days
        if baseline_avg > 0 and recent_24h_tokens >= baseline_avg * 2.0:
            risk_flags.append({
                "id": "token_spike",
                "severity": "warning",
                "title": "Pico de tokens nas últimas 24h",
                "detail": f"Consumo recente ({recent_24h_tokens} tokens) acima de 2x da média diária da janela.",
            })

    return {
        "window_days": days,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "totals": {
            "calls": totals["calls"],
            "tokens": totals["tokens"],
            "cost_usd": round(float(totals["cost_usd"]), 6),
            "cost_brl": round(float(totals["cost_brl"]), 6),
            "tenants_active": len(tenant_ids),
            "automations_calls": totals["automations_calls"],
            "avg_tokens_per_call": round((totals["tokens"] / totals["calls"]), 2) if totals["calls"] > 0 else 0.0,
        },
        "models": models[:10],
        "features": features[:10],
        "automations": automations[:10],
        "call_types": call_types,
        "daily_trend": daily_trend,
        "risk_flags": risk_flags,
    }


@router.get("/finance/dashboard")
async def get_admin_finance_dashboard(
    months: int = Query(default=6, ge=3, le=18),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)

    now = datetime.utcnow()
    month_start = datetime(now.year, now.month, 1)
    month_keys: List[str] = []
    trend_by_month: Dict[str, Dict[str, Any]] = {}
    for index in range(months):
        bucket_start = _shift_month_start(month_start, -(months - 1 - index))
        key = _month_key(bucket_start)
        month_keys.append(key)
        trend_by_month[key] = {
            "month_key": key,
            "month_label": _month_label(key),
            "new_subscriptions": 0,
            "new_mrr": 0.0,
            "cumulative_mrr": 0.0,
        }

    status_keys = ["active", "trialing", "past_due", "canceled", "inactive"]
    status_counts: Dict[str, int] = {key: 0 for key in status_keys}
    plan_breakdown_map: Dict[str, Dict[str, Any]] = {}
    upcoming_renewals: List[Dict[str, Any]] = []
    trial_expirations: List[Dict[str, Any]] = []
    attention_accounts: List[Dict[str, Any]] = []
    total_mrr = 0.0

    psychologists_docs = list(firebase_service.db.collection("psychologists").stream())
    for doc in psychologists_docs:
        raw = doc.to_dict() or {}
        psychologist_id = raw.get("id") or doc.id
        name = raw.get("name") or "Psicólogo"
        email = raw.get("email") or ""
        subscription = raw.get("subscription") or {}

        status = str(subscription.get("status") or "inactive").strip().lower()
        if status not in status_counts:
            status = "inactive"
        status_counts[status] += 1

        plan_name = str(subscription.get("plan_name") or "Plano não definido").strip() or "Plano não definido"
        monthly_amount = _monthly_subscription_amount(subscription)
        started_at = _coerce_datetime(subscription.get("started_at"))
        next_billing_date = _coerce_datetime(subscription.get("next_billing_date"))
        trial_ends_at = _coerce_datetime(subscription.get("trial_ends_at"))
        cancel_at_period_end = bool(subscription.get("cancel_at_period_end"))

        if status in {"active", "trialing"}:
            total_mrr += monthly_amount
            plan_row = plan_breakdown_map.get(plan_name)
            if not plan_row:
                plan_row = {
                    "plan_name": plan_name,
                    "active": 0,
                    "trialing": 0,
                    "mrr": 0.0,
                }
                plan_breakdown_map[plan_name] = plan_row
            if status == "active":
                plan_row["active"] += 1
            else:
                plan_row["trialing"] += 1
            plan_row["mrr"] += monthly_amount

        if started_at:
            started_key = _month_key(started_at)
            if started_key in trend_by_month:
                trend_by_month[started_key]["new_subscriptions"] += 1
                trend_by_month[started_key]["new_mrr"] += monthly_amount

        if next_billing_date and status in {"active", "trialing"}:
            days_left = (next_billing_date.date() - now.date()).days
            if 0 <= days_left <= 30:
                upcoming_renewals.append(
                    {
                        "psychologist_id": psychologist_id,
                        "name": name,
                        "email": email,
                        "plan_name": plan_name,
                        "status": status,
                        "date": _to_iso(next_billing_date),
                        "days_left": days_left,
                        "mrr": round(monthly_amount, 2),
                    }
                )

        if trial_ends_at and status == "trialing":
            days_left = (trial_ends_at.date() - now.date()).days
            if 0 <= days_left <= 30:
                trial_expirations.append(
                    {
                        "psychologist_id": psychologist_id,
                        "name": name,
                        "email": email,
                        "plan_name": plan_name,
                        "trial_ends_at": _to_iso(trial_ends_at),
                        "days_left": days_left,
                        "mrr": round(monthly_amount, 2),
                    }
                )

        if status in {"past_due", "inactive", "canceled"} or cancel_at_period_end:
            reason = "cancel_at_period_end" if cancel_at_period_end and status not in {"past_due", "inactive", "canceled"} else status
            attention_accounts.append(
                {
                    "psychologist_id": psychologist_id,
                    "name": name,
                    "email": email,
                    "plan_name": plan_name,
                    "status": status,
                    "reason": reason,
                    "next_billing_date": _to_iso(next_billing_date),
                    "trial_ends_at": _to_iso(trial_ends_at),
                    "mrr": round(monthly_amount, 2),
                }
            )

    cumulative_mrr = 0.0
    monthly_trend: List[Dict[str, Any]] = []
    for key in month_keys:
        row = trend_by_month[key]
        cumulative_mrr += row["new_mrr"]
        monthly_trend.append(
            {
                **row,
                "new_mrr": round(row["new_mrr"], 2),
                "cumulative_mrr": round(cumulative_mrr, 2),
            }
        )

    active_plus_trialing = status_counts["active"] + status_counts["trialing"]
    plan_breakdown = sorted(
        [
            {
                **item,
                "mrr": round(item["mrr"], 2),
                "accounts": int(item["active"] + item["trialing"]),
            }
            for item in plan_breakdown_map.values()
        ],
        key=lambda value: (value["mrr"], value["accounts"]),
        reverse=True,
    )
    top_plan = plan_breakdown[0] if plan_breakdown else None

    upcoming_renewals.sort(key=lambda value: (value["days_left"], value.get("name") or ""))
    trial_expirations.sort(key=lambda value: (value["days_left"], value.get("name") or ""))
    attention_accounts.sort(key=lambda value: (value.get("reason") != "past_due", value.get("name") or ""))

    mrr = round(total_mrr, 2)
    arr = round(mrr * 12, 2)
    average_ticket = round((mrr / active_plus_trialing), 2) if active_plus_trialing > 0 else 0.0

    return {
        "kpis": {
            "psychologists_total": len(psychologists_docs),
            "subscriptions_active": status_counts["active"],
            "subscriptions_trialing": status_counts["trialing"],
            "subscriptions_past_due": status_counts["past_due"],
            "subscriptions_canceled": status_counts["canceled"],
            "subscriptions_inactive": status_counts["inactive"],
            "pending_subscriptions": status_counts["inactive"] + status_counts["past_due"],
            "monthly_run_rate_mrr": mrr,
            "annual_run_rate_arr": arr,
            "average_ticket_mrr": average_ticket,
        },
        "plan_breakdown": plan_breakdown,
        "top_plan": top_plan,
        "monthly_trend": monthly_trend,
        "upcoming_renewals": upcoming_renewals[:20],
        "trial_expirations": trial_expirations[:20],
        "attention_accounts": attention_accounts[:40],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "window_months": months,
        "renewal_window_days": 30,
    }


@router.get("/psychologists")
async def list_psychologists(
    limit: int = Query(default=200, ge=1, le=500),
    search: Optional[str] = Query(default="", max_length=120),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)

    query = firebase_service.db.collection("psychologists")
    docs = query.stream()
    search_term = (search or "").strip().lower()

    results: List[Dict[str, Any]] = []
    for doc in docs:
        summary = _build_psychologist_summary(doc)
        if search_term:
            haystack = f'{summary["id"]} {summary["name"]} {summary["email"]}'.lower()
            if search_term not in haystack:
                continue
        results.append(summary)

    results.sort(key=lambda item: (item.get("updated_at") or item.get("created_at") or ""), reverse=True)
    return results[:limit]


@router.get("/accountants")
async def list_accountants(owner: bool = Depends(is_owner)):
    _ensure_owner(owner)

    assignment_docs = list(firebase_service.db.collection(ACCOUNTANT_LINK_COLLECTION).stream())
    assignment_count_by_uid: Dict[str, int] = {}
    for doc in assignment_docs:
        item = doc.to_dict() or {}
        accountant_uid = item.get("accountant_uid")
        if isinstance(accountant_uid, str) and accountant_uid:
            assignment_count_by_uid[accountant_uid] = assignment_count_by_uid.get(accountant_uid, 0) + 1

    profiles = list(firebase_service.db.collection(ACCOUNTANT_PROFILE_COLLECTION).stream())
    rows: List[Dict[str, Any]] = []
    for doc in profiles:
        item = doc.to_dict() or {}
        uid = item.get("uid") or doc.id
        rows.append({
            "uid": uid,
            "email": item.get("email"),
            "display_name": item.get("display_name"),
            "phone_number": item.get("phone_number"),
            "roles": item.get("roles") or [],
            "psychologist_ids": item.get("psychologist_ids") or [],
            "assignment_count": assignment_count_by_uid.get(uid, 0),
            "disabled": bool(item.get("disabled")),
            "updated_at": _to_iso(item.get("updated_at")),
            "created_at": _to_iso(item.get("created_at")),
        })

    rows.sort(key=lambda value: value.get("updated_at") or value.get("created_at") or "", reverse=True)
    return rows


@router.get("/accountants/leads")
async def list_accountant_leads(
    limit: int = Query(default=200, ge=1, le=500),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)

    docs = list(firebase_service.db.collection(ACCOUNTANT_LEADS_COLLECTION).stream())
    rows: List[Dict[str, Any]] = []
    for doc in docs:
        item = doc.to_dict() or {}
        rows.append({
            "id": item.get("id") or doc.id,
            "name": item.get("name"),
            "email": item.get("email"),
            "phone": item.get("phone"),
            "office_name": item.get("office_name"),
            "price_per_psychologist": item.get("price_per_psychologist"),
            "pricing_model": item.get("pricing_model"),
            "services": item.get("services") or [],
            "notes": item.get("notes"),
            "status": item.get("status") or "new",
            "created_at": _to_iso(item.get("created_at")),
            "updated_at": _to_iso(item.get("updated_at")),
        })

    rows.sort(key=lambda value: value.get("created_at") or "", reverse=True)
    return rows[:limit]


@router.get("/accountants/assignments")
async def list_accountant_assignments(owner: bool = Depends(is_owner)):
    _ensure_owner(owner)

    psychologist_docs = list(firebase_service.db.collection("psychologists").stream())
    psychologist_map: Dict[str, Dict[str, Any]] = {}
    for doc in psychologist_docs:
        item = doc.to_dict() or {}
        psychologist_map[item.get("id") or doc.id] = item

    assignment_docs = list(firebase_service.db.collection(ACCOUNTANT_LINK_COLLECTION).stream())
    rows: List[Dict[str, Any]] = []
    for doc in assignment_docs:
        item = doc.to_dict() or {}
        psychologist_id = item.get("psychologist_id") or doc.id
        psychologist = psychologist_map.get(psychologist_id) or {}
        rows.append({
            "id": item.get("id") or doc.id,
            "psychologist_id": psychologist_id,
            "psychologist_name": psychologist.get("name") or "Psicólogo",
            "psychologist_email": psychologist.get("email"),
            "accountant_uid": item.get("accountant_uid"),
            "accountant_email": item.get("accountant_email"),
            "accountant_name": item.get("accountant_name"),
            "assigned_at": _to_iso(item.get("assigned_at")),
            "updated_at": _to_iso(item.get("updated_at")),
            "assigned_by": item.get("assigned_by"),
            "status": _normalize_assignment_status(item.get("status")),
            "billing_model": item.get("billing_model") or "mensal",
            "payout_amount": _normalize_money(item.get("payout_amount"), 0.0),
            "psychologist_charge_amount": _normalize_money(item.get("psychologist_charge_amount"), 0.0),
            "relationship_cost_amount": _normalize_money(item.get("relationship_cost_amount"), 0.0),
            "additional_services": _normalize_additional_services(item.get("additional_services") or []),
        })

    rows.sort(key=lambda value: value.get("updated_at") or value.get("assigned_at") or "", reverse=True)
    return rows


@router.post("/accountants/claims/upsert")
async def upsert_accountant_claims(
    payload: AccountantClaimsUpsertPayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)

    mode = (payload.mode or "append").strip().lower()
    if mode not in {"append", "replace"}:
        raise HTTPException(status_code=400, detail="Modo inválido. Use append ou replace.")

    user_record = _resolve_auth_user(uid=payload.uid, email=payload.email)
    next_claims = _build_accountant_claims(
        user_record.custom_claims,
        psychologist_ids=payload.psychologist_ids,
        mode=mode,
    )
    firebase_auth.set_custom_user_claims(user_record.uid, next_claims)

    refreshed = firebase_auth.get_user(user_record.uid)
    profile = _upsert_accountant_profile_from_auth(refreshed)

    if payload.display_name and payload.display_name.strip():
        firebase_service.db.collection(ACCOUNTANT_PROFILE_COLLECTION).document(refreshed.uid).set(
            {"display_name": payload.display_name.strip(), "updated_at": datetime.utcnow()},
            merge=True,
        )
        profile["display_name"] = payload.display_name.strip()

    return {
        "message": "Claims de contador atualizadas com sucesso.",
        "uid": refreshed.uid,
        "email": refreshed.email,
        "roles": _extract_claim_roles(next_claims),
        "psychologist_ids": _get_claim_psychologist_ids(next_claims),
        "profile": profile,
        "updated_by": user.get("uid"),
    }


@router.post("/accountants/assign")
async def assign_accountant_to_psychologist(
    payload: AccountantAssignmentPayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)

    psychologist_id = payload.psychologist_id.strip()
    if not psychologist_id:
        raise HTTPException(status_code=400, detail="psychologist_id é obrigatório.")

    psychologist_data = _get_psychologist_data(psychologist_id)
    user_record = _resolve_auth_user(uid=payload.accountant_uid, email=payload.accountant_email)
    lead = _latest_accountant_lead_by_email(user_record.email)

    billing_model = str(payload.billing_model or "mensal").strip().lower()
    if billing_model not in {"mensal", "anual", "avulso"}:
        raise HTTPException(status_code=400, detail="billing_model inválido. Use mensal, anual ou avulso.")

    payout_amount = payload.payout_amount
    if payout_amount is None and lead:
        payout_amount = _normalize_money(lead.get("price_per_psychologist"), 0.0)
    payout_amount = _normalize_money(payout_amount, 0.0)
    if payout_amount < 0:
        raise HTTPException(status_code=400, detail="payout_amount não pode ser negativo.")

    psychologist_charge_amount = _normalize_money(payload.psychologist_charge_amount, payout_amount)
    if psychologist_charge_amount < 0:
        raise HTTPException(status_code=400, detail="psychologist_charge_amount não pode ser negativo.")

    relationship_cost_amount = _normalize_money(payload.relationship_cost_amount, 0.0)
    if relationship_cost_amount < 0:
        raise HTTPException(status_code=400, detail="relationship_cost_amount não pode ser negativo.")

    additional_services = _normalize_additional_services(payload.additional_services)
    status = _normalize_assignment_status(payload.status)

    # If psychologist already linked to another accountant, remove old claim access first.
    existing_link_ref = firebase_service.db.collection(ACCOUNTANT_LINK_COLLECTION).document(psychologist_id)
    existing_link = existing_link_ref.get()
    if existing_link.exists:
        previous = existing_link.to_dict() or {}
        previous_uid = previous.get("accountant_uid")
        if previous_uid and previous_uid != user_record.uid:
            try:
                previous_user = firebase_auth.get_user(previous_uid)
                prev_claims = _remove_psychologist_from_claims(previous_user.custom_claims, psychologist_id)
                firebase_auth.set_custom_user_claims(previous_uid, prev_claims)
                _upsert_accountant_profile_from_auth(firebase_auth.get_user(previous_uid))
            except firebase_auth.UserNotFoundError:
                pass

    next_claims = _build_accountant_claims(
        user_record.custom_claims,
        psychologist_ids=[psychologist_id],
        mode="append",
    )
    firebase_auth.set_custom_user_claims(user_record.uid, next_claims)
    refreshed_user = firebase_auth.get_user(user_record.uid)
    _upsert_accountant_profile_from_auth(refreshed_user)

    now = datetime.utcnow()
    link_payload = {
        "id": psychologist_id,
        "psychologist_id": psychologist_id,
        "psychologist_name": psychologist_data.get("name"),
        "accountant_uid": refreshed_user.uid,
        "accountant_email": refreshed_user.email,
        "accountant_name": refreshed_user.display_name,
        "status": status,
        "billing_model": billing_model,
        "payout_amount": payout_amount,
        "psychologist_charge_amount": psychologist_charge_amount,
        "relationship_cost_amount": relationship_cost_amount,
        "additional_services": additional_services,
        "lead_id": lead.get("id") if lead else None,
        "assigned_by": user.get("uid"),
        "assigned_at": now,
        "updated_at": now,
    }
    existing_link_ref.set(link_payload, merge=True)

    firebase_service.update(
        "psychologists",
        psychologist_id,
        {
            "accounting": {
                "accountant_uid": refreshed_user.uid,
                "accountant_email": refreshed_user.email,
                "accountant_name": refreshed_user.display_name,
                "status": status,
                "billing_model": billing_model,
                "payout_amount": payout_amount,
                "psychologist_charge_amount": psychologist_charge_amount,
                "relationship_cost_amount": relationship_cost_amount,
                "additional_services": additional_services,
                "assigned_at": now.isoformat(),
                "assigned_by": user.get("uid"),
            }
        },
        user_id=user.get("uid", "owner"),
    )

    return {
        "message": "Contador vinculado ao psicólogo com sucesso.",
        "psychologist_id": psychologist_id,
        "psychologist_name": psychologist_data.get("name"),
        "accountant_uid": refreshed_user.uid,
        "accountant_email": refreshed_user.email,
        "claim_psychologist_ids": _get_claim_psychologist_ids(next_claims),
        "relationship": {
            "status": status,
            "billing_model": billing_model,
            "payout_amount": payout_amount,
            "psychologist_charge_amount": psychologist_charge_amount,
            "relationship_cost_amount": relationship_cost_amount,
            "additional_services": additional_services,
        },
    }


@router.delete("/accountants/assignments/{psychologist_id}")
async def unassign_accountant_from_psychologist(
    psychologist_id: str,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    normalized_psychologist_id = psychologist_id.strip()
    if not normalized_psychologist_id:
        raise HTTPException(status_code=400, detail="psychologist_id inválido.")

    link_ref = firebase_service.db.collection(ACCOUNTANT_LINK_COLLECTION).document(normalized_psychologist_id)
    link_doc = link_ref.get()
    if not link_doc.exists:
        raise HTTPException(status_code=404, detail="Nenhum vínculo de contador encontrado para este psicólogo.")

    link_data = link_doc.to_dict() or {}
    accountant_uid = link_data.get("accountant_uid")
    if isinstance(accountant_uid, str) and accountant_uid:
        try:
            accountant_user = firebase_auth.get_user(accountant_uid)
            next_claims = _remove_psychologist_from_claims(accountant_user.custom_claims, normalized_psychologist_id)
            firebase_auth.set_custom_user_claims(accountant_uid, next_claims)
            _upsert_accountant_profile_from_auth(firebase_auth.get_user(accountant_uid))
        except firebase_auth.UserNotFoundError:
            pass

    link_ref.delete()

    firebase_service.update(
        "psychologists",
        normalized_psychologist_id,
        {"accounting": None},
        user_id=user.get("uid", "owner"),
    )

    return {
        "message": "Vínculo contador-psicólogo removido com sucesso.",
        "psychologist_id": normalized_psychologist_id,
        "removed_by": user.get("uid"),
    }


@router.patch("/accountants/assignments/{psychologist_id}")
async def update_accountant_assignment(
    psychologist_id: str,
    payload: AccountantAssignmentUpdatePayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    normalized_psychologist_id = psychologist_id.strip()
    if not normalized_psychologist_id:
        raise HTTPException(status_code=400, detail="psychologist_id inválido.")

    link_ref = firebase_service.db.collection(ACCOUNTANT_LINK_COLLECTION).document(normalized_psychologist_id)
    link_doc = link_ref.get()
    if not link_doc.exists:
        raise HTTPException(status_code=404, detail="Nenhum vínculo de contador encontrado para este psicólogo.")

    updates: Dict[str, Any] = {}

    if payload.billing_model is not None:
        billing_model = str(payload.billing_model or "").strip().lower()
        if billing_model not in {"mensal", "anual", "avulso"}:
            raise HTTPException(status_code=400, detail="billing_model inválido. Use mensal, anual ou avulso.")
        updates["billing_model"] = billing_model

    if payload.payout_amount is not None:
        payout_amount = _normalize_money(payload.payout_amount, 0.0)
        if payout_amount < 0:
            raise HTTPException(status_code=400, detail="payout_amount não pode ser negativo.")
        updates["payout_amount"] = payout_amount

    if payload.psychologist_charge_amount is not None:
        charge_amount = _normalize_money(payload.psychologist_charge_amount, 0.0)
        if charge_amount < 0:
            raise HTTPException(status_code=400, detail="psychologist_charge_amount não pode ser negativo.")
        updates["psychologist_charge_amount"] = charge_amount

    if payload.relationship_cost_amount is not None:
        relationship_cost = _normalize_money(payload.relationship_cost_amount, 0.0)
        if relationship_cost < 0:
            raise HTTPException(status_code=400, detail="relationship_cost_amount não pode ser negativo.")
        updates["relationship_cost_amount"] = relationship_cost

    if payload.additional_services is not None:
        updates["additional_services"] = _normalize_additional_services(payload.additional_services)

    if payload.status is not None:
        updates["status"] = _normalize_assignment_status(payload.status)

    if not updates:
        raise HTTPException(status_code=400, detail="Nenhuma alteração informada para atualizar.")

    updates["updated_at"] = datetime.utcnow()
    link_ref.set(updates, merge=True)

    refreshed = link_ref.get().to_dict() or {}
    firebase_service.update(
        "psychologists",
        normalized_psychologist_id,
        {
            "accounting": {
                "accountant_uid": refreshed.get("accountant_uid"),
                "accountant_email": refreshed.get("accountant_email"),
                "accountant_name": refreshed.get("accountant_name"),
                "status": _normalize_assignment_status(refreshed.get("status")),
                "billing_model": refreshed.get("billing_model") or "mensal",
                "payout_amount": _normalize_money(refreshed.get("payout_amount"), 0.0),
                "psychologist_charge_amount": _normalize_money(refreshed.get("psychologist_charge_amount"), 0.0),
                "relationship_cost_amount": _normalize_money(refreshed.get("relationship_cost_amount"), 0.0),
                "additional_services": _normalize_additional_services(refreshed.get("additional_services") or []),
                "assigned_at": _to_iso(refreshed.get("assigned_at")),
                "assigned_by": refreshed.get("assigned_by"),
                "updated_at": _to_iso(refreshed.get("updated_at")),
            }
        },
        user_id=user.get("uid", "owner"),
    )

    return {
        "message": "Vínculo contador-psicólogo atualizado.",
        "psychologist_id": normalized_psychologist_id,
        "assignment": {
            "status": _normalize_assignment_status(refreshed.get("status")),
            "billing_model": refreshed.get("billing_model") or "mensal",
            "payout_amount": _normalize_money(refreshed.get("payout_amount"), 0.0),
            "psychologist_charge_amount": _normalize_money(refreshed.get("psychologist_charge_amount"), 0.0),
            "relationship_cost_amount": _normalize_money(refreshed.get("relationship_cost_amount"), 0.0),
            "additional_services": _normalize_additional_services(refreshed.get("additional_services") or []),
        },
    }


@router.post("/psychologists/{psychologist_id}/support/complete-onboarding")
async def complete_onboarding(
    psychologist_id: str,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    _get_psychologist_data(psychologist_id)

    firebase_service.update(
        "psychologists",
        psychologist_id,
        {"setup_completed": True},
        user_id=user.get("uid", "owner"),
    )
    return {"message": "Onboarding marcado como concluído."}


@router.post("/psychologists/{psychologist_id}/support/reset-ui")
async def reset_ui_settings(
    psychologist_id: str,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    data = _get_psychologist_data(psychologist_id)

    settings = data.get("settings") or {}
    updated_settings = {**settings, "ui": DEFAULT_UI_SETTINGS}

    firebase_service.update(
        "psychologists",
        psychologist_id,
        {"settings": updated_settings},
        user_id=user.get("uid", "owner"),
    )
    return {"message": "Preferências de interface resetadas."}


@router.post("/psychologists/{psychologist_id}/support/set-subscription")
async def set_subscription_status(
    psychologist_id: str,
    payload: SubscriptionStatusUpdate,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    data = _get_psychologist_data(psychologist_id)

    status = payload.status.strip().lower()
    if status not in ALLOWED_SUBSCRIPTION_STATUS:
        raise HTTPException(status_code=400, detail="Status de assinatura inválido.")

    subscription = data.get("subscription") or {}
    updated_subscription = {**subscription, "status": status}
    if status == "active" and not updated_subscription.get("started_at"):
        updated_subscription["started_at"] = datetime.utcnow().isoformat()

    firebase_service.update(
        "psychologists",
        psychologist_id,
        {"subscription": updated_subscription},
        user_id=user.get("uid", "owner"),
    )
    return {"message": f"Assinatura atualizada para '{status}'."}


@router.post("/psychologists/{psychologist_id}/support/grant-access")
async def grant_full_access(
    psychologist_id: str,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    data = _get_psychologist_data(psychologist_id)

    subscription = data.get("subscription") or {}
    updated_subscription = {**subscription, "status": "active"}
    if not updated_subscription.get("started_at"):
        updated_subscription["started_at"] = datetime.utcnow().isoformat()

    firebase_service.update(
        "psychologists",
        psychologist_id,
        {
            "setup_completed": True,
            "subscription": updated_subscription,
        },
        user_id=user.get("uid", "owner"),
    )
    return {"message": "Acesso liberado (onboarding + assinatura ativa)."}


@router.delete("/psychologists/{psychologist_id}")
async def delete_psychologist_account(
    psychologist_id: str,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    _get_psychologist_data(psychologist_id)

    # Remove the main psychologist profile.
    firebase_service.delete(
        "psychologists",
        psychologist_id,
        user_id=user.get("uid", "owner"),
    )

    # Remove related phone identity bindings to avoid stale UID links.
    identity_docs = list(
        firebase_service.db.collection("auth_phone_identities").where("uid", "==", psychologist_id).stream()
    )
    for doc in identity_docs:
        firebase_service.delete(
            "auth_phone_identities",
            doc.id,
            user_id=user.get("uid", "owner"),
        )

    # Try to remove Firebase Auth account (if it exists).
    auth_account_removed = False
    try:
        firebase_auth.delete_user(psychologist_id)
        auth_account_removed = True
    except firebase_auth.UserNotFoundError:
        auth_account_removed = False
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao remover credencial de autenticação: {exc}")

    return {
        "message": "Conta do psicólogo removida com sucesso.",
        "auth_account_removed": auth_account_removed,
        "phone_identities_removed": len(identity_docs),
    }


@router.get("/ai-prompts")
async def list_ai_prompts(
    group: Optional[str] = Query(default=None, max_length=80),
    search: Optional[str] = Query(default="", max_length=160),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    items = list_prompt_bundles(group=group, search=search)
    groups = sorted({str(item.get("group") or "") for item in list_prompt_definitions() if item.get("group")})
    return {
        "items": items,
        "groups": groups,
        "total": len(items),
    }


@router.post("/ai-prompts")
async def create_ai_prompt_definition(
    payload: AIPromptDefinitionCreatePayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    data = payload.model_dump()
    data["usage_map"] = [entry.model_dump(exclude_none=True) for entry in payload.usage_map]
    try:
        bundle = create_prompt_definition(
            prompt_id=payload.id,
            payload=data,
            updated_by=user.get("uid", "owner"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "message": "Prompt cadastrado com sucesso.",
        "item": bundle,
    }


@router.put("/ai-prompts/{prompt_id}/definition")
async def update_ai_prompt_definition(
    prompt_id: str,
    payload: AIPromptDefinitionUpdatePayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    existing = get_prompt_bundle(prompt_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Prompt não encontrado.")

    updates = payload.model_dump(exclude_unset=True)
    if "usage_map" in updates and updates["usage_map"] is not None:
        normalized_usage: List[Dict[str, Any]] = []
        for entry in updates["usage_map"]:
            if isinstance(entry, dict):
                normalized_usage.append({k: v for k, v in entry.items() if v is not None})
            else:
                normalized_usage.append(entry.model_dump(exclude_none=True))
        updates["usage_map"] = normalized_usage
    updates = {key: value for key, value in updates.items() if value is not None}

    if "name" not in updates:
        updates["name"] = existing.get("name")
    if "group" not in updates:
        updates["group"] = existing.get("group")
    if "kind" not in updates:
        updates["kind"] = existing.get("kind")
    if "description" not in updates:
        updates["description"] = existing.get("description")
    if "sort_order" not in updates:
        updates["sort_order"] = existing.get("sort_order", 9999)
    if "placeholders" not in updates:
        updates["placeholders"] = existing.get("placeholders") or []
    if "sample_context" not in updates:
        updates["sample_context"] = existing.get("sample_context") or {}
    if "playground_default_input" not in updates:
        updates["playground_default_input"] = existing.get("playground_default_input")
    if "usage_map" not in updates:
        updates["usage_map"] = existing.get("usage_map") or []

    # For built-ins, default_template remains on code registry and is edited via override endpoint.
    if existing.get("is_custom"):
        updates["default_template"] = updates.get("default_template") or existing.get("default_template")

    try:
        bundle = save_prompt_definition(
            prompt_id=prompt_id,
            payload=updates,
            updated_by=user.get("uid", "owner"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "message": "Metadados do prompt atualizados com sucesso.",
        "item": bundle,
    }


@router.get("/ai-prompts/models")
async def list_ai_prompt_models(owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    return {"items": _model_metadata()}


@router.get("/ai-pricing")
async def list_ai_model_pricing(
    model_id: Optional[str] = Query(default=None, max_length=120),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    items = _list_ai_pricing_rules(model_id=model_id)
    return {
        "items": items,
        "models": _model_metadata(),
        "count": len(items),
    }


@router.post("/ai-pricing")
async def create_ai_model_pricing_rule(
    payload: AdminAIModelPricingCreatePayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)

    model_id = _normalize_model_id_for_pricing(payload.model_id)
    if not model_id:
        raise HTTPException(status_code=400, detail="model_id inválido.")

    effective_from = _normalize_pricing_effective_from(payload.effective_from)
    now = datetime.utcnow()
    doc_source = f"{model_id}|{effective_from.isoformat()}"
    digest = hashlib.sha1(doc_source.encode("utf-8")).hexdigest()[:12]
    doc_id = f"{model_id.replace('-', '_')}__{digest}"

    data = {
        "id": doc_id,
        "model_id": model_id,
        "effective_from": effective_from,
        "input_usd_per_1k": max(0.0, float(payload.input_usd_per_1k)),
        "output_usd_per_1k": max(0.0, float(payload.output_usd_per_1k)),
        "note": (payload.note or "").strip() or None,
        "created_by": user.get("uid", "owner"),
        "updated_by": user.get("uid", "owner"),
        "created_at": now,
        "updated_at": now,
    }
    firebase_service.db.collection(AI_MODEL_PRICING_COLLECTION).document(doc_id).set(data, merge=True)

    doc = firebase_service.db.collection(AI_MODEL_PRICING_COLLECTION).document(doc_id).get()
    item = _ai_pricing_doc_to_payload(doc)
    return {"message": "Regra de preço salva com sucesso.", "item": item}


@router.put("/ai-pricing/{rule_id}")
async def update_ai_model_pricing_rule(
    rule_id: str,
    payload: AdminAIModelPricingUpdatePayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    doc_ref = firebase_service.db.collection(AI_MODEL_PRICING_COLLECTION).document(rule_id)
    doc = doc_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Regra de preço não encontrada.")

    updates = payload.model_dump(exclude_unset=True)
    patch: Dict[str, Any] = {}
    if "effective_from" in updates:
        patch["effective_from"] = _normalize_pricing_effective_from(str(updates["effective_from"]))
    if "input_usd_per_1k" in updates and updates["input_usd_per_1k"] is not None:
        patch["input_usd_per_1k"] = max(0.0, float(updates["input_usd_per_1k"]))
    if "output_usd_per_1k" in updates and updates["output_usd_per_1k"] is not None:
        patch["output_usd_per_1k"] = max(0.0, float(updates["output_usd_per_1k"]))
    if "note" in updates:
        patch["note"] = str(updates["note"] or "").strip() or None

    patch["updated_at"] = datetime.utcnow()
    patch["updated_by"] = user.get("uid", "owner")
    doc_ref.set(patch, merge=True)

    updated = doc_ref.get()
    item = _ai_pricing_doc_to_payload(updated)
    return {"message": "Regra de preço atualizada.", "item": item}


@router.delete("/ai-pricing/{rule_id}")
async def delete_ai_model_pricing_rule(
    rule_id: str,
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    doc_ref = firebase_service.db.collection(AI_MODEL_PRICING_COLLECTION).document(rule_id)
    doc = doc_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Regra de preço não encontrada.")
    doc_ref.delete()
    return {"message": "Regra removida com sucesso.", "id": rule_id}


@router.get("/billing-matrix")
async def list_billing_matrix_admin(
    plan_code: Optional[str] = Query(default=None, max_length=40),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    normalized_plan_code = normalize_plan_code(plan_code)
    versions = list_billing_matrix_versions(plan_code=normalized_plan_code or None)
    now = datetime.utcnow()

    active_version_by_plan: Dict[str, str] = {}
    for item in versions:
        code = str(item.get("plan_code") or "").strip().lower()
        effective_from = _coerce_datetime(item.get("effective_from")) or datetime.min
        if effective_from > now:
            continue
        current_id = active_version_by_plan.get(code)
        if not current_id:
            active_version_by_plan[code] = str(item.get("id") or "")
            continue
        current = next((entry for entry in versions if str(entry.get("id") or "") == current_id), None)
        current_effective = _coerce_datetime(current.get("effective_from")) if current else datetime.min
        if effective_from > (current_effective or datetime.min):
            active_version_by_plan[code] = str(item.get("id") or "")

    enriched: List[Dict[str, Any]] = []
    for item in versions:
        code = str(item.get("plan_code") or "").strip().lower()
        effective_from = _coerce_datetime(item.get("effective_from")) or datetime.min
        is_future = effective_from > now
        active_id = active_version_by_plan.get(code)
        status = "scheduled" if is_future else ("active" if active_id == str(item.get("id") or "") else "historical")
        enriched.append(
            {
                **item,
                "timeline_status": status,
                "is_locked": status in {"active", "historical"},
            }
        )

    catalog = list_billing_catalog(as_of=now)
    if normalized_plan_code:
        current_plan = catalog.get(normalized_plan_code) or get_plan_by_code(normalized_plan_code, as_of=now)
        catalog = {normalized_plan_code: current_plan}

    return {
        "default_plan_code": DEFAULT_PLAN_CODE,
        "as_of": now.isoformat(),
        "plans": catalog,
        "versions": enriched,
        "count": len(enriched),
    }


@router.get("/billing-matrix/resolve")
async def resolve_billing_matrix_admin(
    plan_code: Optional[str] = Query(default=None, max_length=40),
    at: Optional[str] = Query(default=None, max_length=40),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    resolved_at = _normalize_pricing_effective_from(at) if at else datetime.utcnow()
    normalized_plan_code = normalize_plan_code(plan_code)

    if normalized_plan_code:
        plan = get_plan_by_code(normalized_plan_code, as_of=resolved_at)
        return {
            "as_of": resolved_at.isoformat(),
            "plan_code": normalized_plan_code,
            "plan": plan,
        }

    plans = list_billing_catalog(as_of=resolved_at)
    return {
        "as_of": resolved_at.isoformat(),
        "plans": plans,
        "count": len(plans),
    }


@router.get("/billing-matrix/audit")
async def list_billing_matrix_audit(
    limit: int = Query(default=80, ge=1, le=BILLING_MATRIX_AUDIT_LOG_LIMIT),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    items = _list_billing_matrix_audit_entries(limit=limit)
    return {
        "items": items,
        "count": len(items),
    }


@router.post("/billing-matrix")
async def create_billing_matrix_version(
    payload: AdminBillingMatrixVersionCreatePayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    now = datetime.utcnow()

    plan_code = normalize_plan_code(payload.plan_code)
    if not plan_code:
        raise HTTPException(status_code=400, detail="plan_code inválido.")

    effective_from = _normalize_pricing_effective_from(payload.effective_from)
    if effective_from < now:
        raise HTTPException(
            status_code=400,
            detail="effective_from deve ser igual ou posterior ao momento atual para evitar alteração retroativa.",
        )

    doc_id = _build_billing_matrix_doc_id(plan_code, effective_from)
    doc_ref = firebase_service.db.collection(BILLING_MATRIX_COLLECTION).document(doc_id)
    if doc_ref.get().exists:
        raise HTTPException(status_code=409, detail="Já existe uma versão para este plano nessa data de vigência.")

    fallback = get_plan_by_code(plan_code, as_of=now)
    plan_name = (payload.plan_name or str(fallback.get("plan_name") or plan_code.upper())).strip()
    if not plan_name:
        raise HTTPException(status_code=400, detail="plan_name inválido.")

    data = {
        "id": doc_id,
        "plan_code": plan_code,
        "effective_from": effective_from,
        "plan_name": plan_name,
        "subscription_amount": max(0.0, float(payload.subscription_amount)),
        "billing_cycle": _normalize_billing_cycle(payload.billing_cycle),
        "currency": _normalize_currency(payload.currency),
        "payment_mode": _normalize_payment_mode(payload.payment_mode),
        "payment_fee_included": bool(payload.payment_fee_included),
        "checkout_fee_percent": max(0.0, min(100.0, float(payload.checkout_fee_percent))),
        "included_tokens_monthly": max(0, int(payload.included_tokens_monthly)),
        "token_overage_unit_price": max(0.0, float(payload.token_overage_unit_price)),
        "accountant_payout_fee_percent": max(0.0, min(100.0, float(payload.accountant_payout_fee_percent))),
        "ai_feature_prices": _normalize_ai_feature_prices_map(payload.ai_feature_prices),
        "features_enabled": _normalize_features_enabled(payload.features_enabled),
        "feature_limits": _normalize_feature_limits(payload.feature_limits),
        "note": (payload.note or "").strip() or None,
        "created_by": user.get("uid", "owner"),
        "updated_by": user.get("uid", "owner"),
        "created_at": now,
        "updated_at": now,
    }

    firebase_service.create(BILLING_MATRIX_COLLECTION, data, user_id=user.get("uid", "owner"))
    item = next(
        (entry for entry in list_billing_matrix_versions(plan_code=plan_code) if str(entry.get("id") or "") == doc_id),
        None,
    )
    return {
        "message": "Versão da matriz de pacotes criada com sucesso.",
        "item": item or data,
    }


@router.put("/billing-matrix/{version_id}")
async def update_billing_matrix_version(
    version_id: str,
    payload: AdminBillingMatrixVersionUpdatePayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    now = datetime.utcnow()
    normalized_version_id = version_id.strip()
    if not normalized_version_id:
        raise HTTPException(status_code=400, detail="version_id inválido.")

    doc_ref = firebase_service.db.collection(BILLING_MATRIX_COLLECTION).document(normalized_version_id)
    doc = doc_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Versão da matriz não encontrada.")

    existing = doc.to_dict() or {}
    plan_code = normalize_plan_code(existing.get("plan_code"))
    if not plan_code:
        raise HTTPException(status_code=400, detail="Versão inválida: plan_code ausente.")

    current_effective_from = _coerce_datetime(existing.get("effective_from"))
    if current_effective_from is None:
        raise HTTPException(status_code=400, detail="Versão inválida: effective_from ausente.")
    if _is_locked_billing_matrix_version(current_effective_from, now):
        raise HTTPException(
            status_code=409,
            detail="Esta versão já entrou em vigor e não pode ser editada. Crie uma nova versão futura.",
        )

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="Nenhuma alteração informada.")

    patch: Dict[str, Any] = {}
    next_effective_from = current_effective_from
    if "effective_from" in updates and updates["effective_from"] is not None:
        next_effective_from = _normalize_pricing_effective_from(str(updates["effective_from"]))
        if next_effective_from <= now:
            raise HTTPException(
                status_code=400,
                detail="effective_from deve permanecer no futuro para manter histórico imutável.",
            )
        patch["effective_from"] = next_effective_from

    if "plan_name" in updates:
        plan_name = str(updates["plan_name"] or "").strip()
        if not plan_name:
            raise HTTPException(status_code=400, detail="plan_name inválido.")
        patch["plan_name"] = plan_name

    if "subscription_amount" in updates and updates["subscription_amount"] is not None:
        patch["subscription_amount"] = max(0.0, float(updates["subscription_amount"]))

    if "billing_cycle" in updates and updates["billing_cycle"] is not None:
        patch["billing_cycle"] = _normalize_billing_cycle(str(updates["billing_cycle"]))

    if "currency" in updates and updates["currency"] is not None:
        patch["currency"] = _normalize_currency(str(updates["currency"]))

    if "payment_mode" in updates and updates["payment_mode"] is not None:
        patch["payment_mode"] = _normalize_payment_mode(str(updates["payment_mode"]))

    if "payment_fee_included" in updates and updates["payment_fee_included"] is not None:
        patch["payment_fee_included"] = bool(updates["payment_fee_included"])

    if "checkout_fee_percent" in updates and updates["checkout_fee_percent"] is not None:
        patch["checkout_fee_percent"] = max(0.0, min(100.0, float(updates["checkout_fee_percent"])))

    if "included_tokens_monthly" in updates and updates["included_tokens_monthly"] is not None:
        patch["included_tokens_monthly"] = max(0, int(updates["included_tokens_monthly"]))

    if "token_overage_unit_price" in updates and updates["token_overage_unit_price"] is not None:
        patch["token_overage_unit_price"] = max(0.0, float(updates["token_overage_unit_price"]))

    if "accountant_payout_fee_percent" in updates and updates["accountant_payout_fee_percent"] is not None:
        patch["accountant_payout_fee_percent"] = max(0.0, min(100.0, float(updates["accountant_payout_fee_percent"])))

    if "ai_feature_prices" in updates and updates["ai_feature_prices"] is not None:
        patch["ai_feature_prices"] = _normalize_ai_feature_prices_map(updates["ai_feature_prices"])

    if "features_enabled" in updates and updates["features_enabled"] is not None:
        patch["features_enabled"] = _normalize_features_enabled(updates["features_enabled"])

    if "feature_limits" in updates and updates["feature_limits"] is not None:
        patch["feature_limits"] = _normalize_feature_limits(updates["feature_limits"])

    if "note" in updates:
        patch["note"] = str(updates["note"] or "").strip() or None

    if not patch:
        raise HTTPException(status_code=400, detail="Nenhuma alteração válida para atualizar.")

    next_doc_id = _build_billing_matrix_doc_id(plan_code, next_effective_from)
    replacement = {
        **existing,
        **patch,
        "id": next_doc_id,
        "plan_code": plan_code,
        "effective_from": next_effective_from,
        "updated_at": now,
        "updated_by": user.get("uid", "owner"),
    }

    if next_doc_id == normalized_version_id:
        firebase_service.update(BILLING_MATRIX_COLLECTION, normalized_version_id, replacement, user_id=user.get("uid", "owner"))
    else:
        replacement_ref = firebase_service.db.collection(BILLING_MATRIX_COLLECTION).document(next_doc_id)
        if replacement_ref.get().exists:
            raise HTTPException(status_code=409, detail="Já existe uma versão para este plano nessa data de vigência.")
        firebase_service.create(BILLING_MATRIX_COLLECTION, replacement, user_id=user.get("uid", "owner"))
        firebase_service.delete(BILLING_MATRIX_COLLECTION, normalized_version_id, user_id=user.get("uid", "owner"))

    item = next(
        (entry for entry in list_billing_matrix_versions(plan_code=plan_code) if str(entry.get("id") or "") == next_doc_id),
        None,
    )
    return {
        "message": "Versão da matriz atualizada com sucesso.",
        "item": item or replacement,
        "replaced_version_id": normalized_version_id if next_doc_id != normalized_version_id else None,
    }


@router.delete("/billing-matrix/{version_id}")
async def delete_billing_matrix_version(
    version_id: str,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    now = datetime.utcnow()
    normalized_version_id = version_id.strip()
    if not normalized_version_id:
        raise HTTPException(status_code=400, detail="version_id inválido.")

    doc_ref = firebase_service.db.collection(BILLING_MATRIX_COLLECTION).document(normalized_version_id)
    doc = doc_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Versão da matriz não encontrada.")

    data = doc.to_dict() or {}
    effective_from = _coerce_datetime(data.get("effective_from"))
    if effective_from is None:
        raise HTTPException(status_code=400, detail="Versão inválida: effective_from ausente.")
    if _is_locked_billing_matrix_version(effective_from, now):
        raise HTTPException(
            status_code=409,
            detail="Esta versão já entrou em vigor e não pode ser removida. Mantenha o histórico e crie nova versão.",
        )

    firebase_service.delete(BILLING_MATRIX_COLLECTION, normalized_version_id, user_id=user.get("uid", "owner"))
    return {
        "message": "Versão futura removida com sucesso.",
        "id": normalized_version_id,
    }


@router.post("/billing-matrix/seed-defaults")
async def seed_billing_matrix_defaults(owner: bool = Depends(is_owner), user: Dict[str, Any] = Depends(get_current_user)):
    _ensure_owner(owner)
    now = datetime.utcnow()
    target_effective_from = _tomorrow_brt_midnight_utc()

    catalog_today = list_billing_catalog(as_of=now)
    created: List[Dict[str, Any]] = []

    for code, plan in catalog_today.items():
        normalized_code = normalize_plan_code(code)
        versions = list_billing_matrix_versions(plan_code=normalized_code)
        if any((_coerce_datetime(v.get("effective_from")) or datetime.min) >= target_effective_from for v in versions):
            continue

        doc_id = _build_billing_matrix_doc_id(normalized_code, target_effective_from)
        doc_ref = firebase_service.db.collection(BILLING_MATRIX_COLLECTION).document(doc_id)
        if doc_ref.get().exists:
            continue

        data = {
            "id": doc_id,
            "plan_code": normalized_code,
            "effective_from": target_effective_from,
            "plan_name": plan.get("plan_name") or normalized_code.upper(),
            "subscription_amount": max(0.0, float(plan.get("subscription_amount") or plan.get("amount") or 0.0)),
            "billing_cycle": str(plan.get("billing_cycle") or "monthly"),
            "currency": str(plan.get("currency") or "BRL"),
            "payment_mode": str(plan.get("payment_mode") or "mock"),
            "payment_fee_included": bool(plan.get("payment_fee_included", False)),
            "checkout_fee_percent": max(0.0, min(100.0, float(plan.get("checkout_fee_percent") or 0.0))),
            "included_tokens_monthly": int(plan.get("included_tokens_monthly") or 0),
            "token_overage_unit_price": float(plan.get("token_overage_unit_price") or 0.0),
            "accountant_payout_fee_percent": max(0.0, min(100.0, float(plan.get("accountant_payout_fee_percent") or 0.0))),
            "ai_feature_prices": plan.get("ai_feature_prices") or {},
            "features_enabled": _normalize_features_enabled(plan.get("features_enabled") or []),
            "feature_limits": _normalize_feature_limits(plan.get("feature_limits") or {}),
            "note": plan.get("note"),
            "created_by": user.get("uid", "owner"),
            "updated_by": user.get("uid", "owner"),
            "created_at": now,
            "updated_at": now,
        }

        firebase_service.create(BILLING_MATRIX_COLLECTION, data, user_id=user.get("uid", "owner"))
        created.append({"plan_code": normalized_code, "id": doc_id})

    return {
        "message": "Seed executado.",
        "effective_from": target_effective_from.isoformat(),
        "created": created,
        "count": len(created),
    }


@router.get("/feature-grants")
async def list_feature_grants(
    user_id: Optional[str] = Query(default=None, max_length=200),
    tenant_id: Optional[str] = Query(default=None, max_length=200),
    feature_code: Optional[str] = Query(default=None, max_length=120),
    active_only: bool = Query(default=False),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    query = firebase_service.db.collection(FEATURE_GRANTS_COLLECTION)
    if user_id:
        query = query.where("user_id", "==", user_id)
    if tenant_id:
        query = query.where("tenant_id", "==", tenant_id)
    if feature_code:
        query = query.where("feature_code", "==", feature_code)

    now = datetime.utcnow()
    items: List[Dict[str, Any]] = []
    for doc in query.stream():
        payload = _feature_grant_doc_to_payload(doc)
        if active_only:
            expires_at = _coerce_datetime(payload.get("expires_at"))
            if expires_at and expires_at < now:
                continue
        items.append(payload)

    items.sort(key=lambda item: item.get("expires_at") or "", reverse=False)
    return {"items": items, "count": len(items)}


@router.post("/feature-grants")
async def create_feature_grant(
    payload: FeatureGrantCreatePayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    now = datetime.utcnow()

    expires_at = _coerce_datetime(payload.expires_at) if payload.expires_at else None
    doc_ref = firebase_service.db.collection(FEATURE_GRANTS_COLLECTION).document()
    data = {
        "id": doc_ref.id,
        "user_id": payload.user_id.strip(),
        "tenant_id": payload.tenant_id.strip(),
        "feature_code": payload.feature_code.strip(),
        "grant_type": payload.grant_type,
        "limit_value": payload.limit_value,
        "expires_at": expires_at,
        "granted_by": user.get("uid", "owner"),
        "created_at": now,
        "updated_at": now,
    }
    doc_ref.set(data, merge=True)
    return {"message": "Grant criado.", "item": _feature_grant_doc_to_payload(doc_ref.get())}


@router.put("/feature-grants/{grant_id}")
async def update_feature_grant(
    grant_id: str,
    payload: FeatureGrantUpdatePayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    doc_ref = firebase_service.db.collection(FEATURE_GRANTS_COLLECTION).document(grant_id)
    doc = doc_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Grant não encontrado.")

    updates = payload.model_dump(exclude_unset=True)
    patch: Dict[str, Any] = {}
    if "grant_type" in updates and updates["grant_type"]:
        patch["grant_type"] = updates["grant_type"]
    if "limit_value" in updates:
        patch["limit_value"] = updates.get("limit_value")
    if "expires_at" in updates:
        patch["expires_at"] = _coerce_datetime(updates.get("expires_at")) if updates.get("expires_at") else None

    if not patch:
        raise HTTPException(status_code=400, detail="Nenhuma alteração informada.")

    patch["updated_at"] = datetime.utcnow()
    patch["granted_by"] = user.get("uid", "owner")
    doc_ref.set(patch, merge=True)
    return {"message": "Grant atualizado.", "item": _feature_grant_doc_to_payload(doc_ref.get())}


@router.delete("/feature-grants/{grant_id}")
async def delete_feature_grant(
    grant_id: str,
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    doc_ref = firebase_service.db.collection(FEATURE_GRANTS_COLLECTION).document(grant_id)
    doc = doc_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Grant não encontrado.")
    doc_ref.delete()
    return {"message": "Grant removido.", "id": grant_id}


@router.get("/feature-access/resolve")
async def resolve_feature_access_admin(
    user_id: str = Query(..., max_length=200),
    tenant_id: str = Query(..., max_length=200),
    feature_code: str = Query(..., max_length=120),
    at: Optional[str] = Query(default=None, max_length=40),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    resolved_at = _coerce_datetime(at) or datetime.utcnow()
    grant_result = resolve_feature_access(user_id=user_id, tenant_id=tenant_id, feature_code=feature_code, at=resolved_at)
    if grant_result.get("source") != "grant":
        plan = _resolve_plan_for_tenant(tenant_id, resolved_at)
        allowed = feature_code in (plan.get("features_enabled") or [])
        limit_value = (plan.get("feature_limits") or {}).get(feature_code)
        if allowed or limit_value is not None:
            grant_result = {
                "allowed": allowed or limit_value is not None,
                "limit_value": limit_value,
                "source": "plan",
            }
        else:
            grant_result = {"allowed": False, "limit_value": None, "source": "plan"}
    return {
        "as_of": resolved_at.isoformat(),
        "feature_code": feature_code,
        **grant_result,
    }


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
        raise HTTPException(status_code=404, detail="Tarefa de aprovação não encontrada.")

    return {
        "message": "Decisão registrada com sucesso.",
        "task": _to_iso_deep(task.model_dump()),
    }


@router.post("/approvals/expire-pending")
async def expire_pending_approvals(
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    expired = approval_manager.expire_pending_tasks()
    return {
        "message": "Rotina de expiração executada.",
        "expired": int(expired),
    }


@router.get("/ai-prompts/{prompt_id}")
async def get_ai_prompt(prompt_id: str, owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    bundle = get_prompt_bundle(prompt_id)
    if not bundle:
        raise HTTPException(status_code=404, detail="Prompt não encontrado.")
    return bundle


@router.get("/ai-prompts/{prompt_id}/preview")
async def preview_ai_prompt(prompt_id: str, owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    bundle = get_prompt_bundle(prompt_id)
    if not bundle:
        raise HTTPException(status_code=404, detail="Prompt não encontrado.")
    return {
        "prompt_id": prompt_id,
        "preview": get_prompt_preview(prompt_id),
    }


@router.post("/ai-prompts/{prompt_id}/compare")
async def compare_ai_prompt_outputs(
    prompt_id: str,
    payload: AIPromptComparePayload,
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    bundle = get_prompt_bundle(prompt_id)
    if not bundle:
        raise HTTPException(status_code=404, detail="Prompt não encontrado.")

    template_text = (payload.template or "").strip() or str(bundle.get("current_template") or "").strip()
    if not template_text:
        raise HTTPException(status_code=400, detail="Template do prompt está vazio.")

    input_text = (payload.input_text or "").strip() or get_prompt_default_input(prompt_id)
    requested_models = [str(item).strip() for item in (payload.model_ids or []) if str(item).strip()]
    model_ids = requested_models or [str(item.get("id")) for item in _supported_prompt_models()]

    tasks = [_run_prompt_comparison_case(model_id, template_text, input_text) for model_id in model_ids]
    results = await asyncio.gather(*tasks)
    return {
        "prompt_id": prompt_id,
        "input_text": input_text,
        "template": template_text,
        "results": results,
    }


@router.put("/ai-prompts/{prompt_id}")
async def update_ai_prompt(
    prompt_id: str,
    payload: AIPromptUpdatePayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    try:
        bundle = save_prompt_override(
            prompt_id=prompt_id,
            template=payload.template,
            notes=payload.notes,
            updated_by=user.get("uid", "owner"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return {
        "message": "Prompt atualizado com sucesso.",
        "item": bundle,
    }


@router.put("/ai-prompts/{prompt_id}/model-override")
async def update_ai_prompt_model_override(
    prompt_id: str,
    payload: AIPromptModelOverridePayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)

    model_id = (payload.model_id or "").strip()
    try:
        if model_id:
            bundle = save_prompt_model_override(
                prompt_id=prompt_id,
                model_id=model_id,
                updated_by=user.get("uid", "owner"),
            )
            message = "Override de modelo salvo com sucesso."
        else:
            clear_prompt_model_override(prompt_id)
            bundle = get_prompt_bundle(prompt_id)
            message = "Override de modelo removido."
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return {
        "message": message,
        "item": bundle,
    }


@router.delete("/ai-prompts/{prompt_id}/override")
async def reset_ai_prompt_override(
    prompt_id: str,
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    try:
        removed = clear_prompt_override(prompt_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "message": "Override removido. Prompt voltou para o padrão.",
        "removed_override": removed,
        "item": get_prompt_bundle(prompt_id),
    }


@router.get("/onboarding-faq")
async def list_onboarding_faq_admin(
    include_archived: bool = Query(default=False),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)
    items = _list_onboarding_faq_items(include_archived=include_archived)
    return {
        "steps": _group_onboarding_faq_items(items),
        "total": len(items),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


@router.post("/onboarding-faq")
async def create_onboarding_faq_item(
    payload: AdminOnboardingFaqCreatePayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)

    step = _safe_onboarding_step(payload.step)
    status = _normalize_faq_status(payload.status)
    question = payload.question.strip()
    answer = (payload.answer or "").strip()
    if not question:
        raise HTTPException(status_code=400, detail="Pergunta é obrigatória.")
    if status == "active" and not answer:
        raise HTTPException(status_code=400, detail="Resposta é obrigatória para status active.")

    order = payload.order if payload.order is not None else _faq_order_for_new_item(step)
    aliases = _normalize_aliases(payload.aliases)
    normalized_question = _normalize_faq_text(question)
    now = datetime.now(timezone.utc)
    meta = _default_onboarding_meta(step)

    title = (payload.title or "").strip() or meta["title"]
    guidance = (payload.guidance or "").strip() or meta["guidance"]
    source = (payload.source or "manual").strip() or "manual"

    doc_ref = firebase_service.db.collection(ONBOARDING_FAQ_COLLECTION).document()
    data = {
        "id": doc_ref.id,
        "step": step,
        "order": order,
        "status": status,
        "question": question,
        "answer": answer,
        "aliases": aliases,
        "title": title,
        "guidance": guidance,
        "source": source,
        "normalized_question": normalized_question,
        "hit_count": 0,
        "created_by": user.get("uid", "owner"),
        "updated_by": user.get("uid", "owner"),
        "created_at": now,
        "updated_at": now,
    }
    doc_ref.set(data, merge=True)
    return {
        "message": "Pergunta do onboarding FAQ criada com sucesso.",
        "item": _faq_doc_to_payload(doc_ref.get()),
    }


@router.post("/onboarding-faq/reorder")
async def reorder_onboarding_faq_items(
    payload: AdminOnboardingFaqReorderPayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    if not payload.items:
        raise HTTPException(status_code=400, detail="Nenhum item informado para reordenação.")

    now = datetime.now(timezone.utc)
    updated_count = 0
    for entry in payload.items:
        item_id = entry.id.strip()
        if not item_id:
            continue
        doc_ref = firebase_service.db.collection(ONBOARDING_FAQ_COLLECTION).document(item_id)
        doc = doc_ref.get()
        if not doc.exists:
            raise HTTPException(status_code=404, detail=f"Item não encontrado: {item_id}")
        doc_ref.set(
            {
                "step": _safe_onboarding_step(entry.step),
                "order": int(entry.order),
                "updated_at": now,
                "updated_by": user.get("uid", "owner"),
            },
            merge=True,
        )
        updated_count += 1

    return {
        "message": "Ordenação do onboarding FAQ atualizada com sucesso.",
        "updated": updated_count,
    }


@router.post("/onboarding-faq/brainstorm")
async def brainstorm_onboarding_faq(
    payload: AdminOnboardingFaqBrainstormPayload,
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)

    step = _safe_onboarding_step(payload.step)
    count = int(payload.count)
    meta = _default_onboarding_meta(step)
    goal = (payload.goal or "").strip()
    existing_questions = _normalize_string_list(payload.existing_questions)[:60]
    model_id = (payload.model_id or os.getenv("ONBOARDING_FAQ_BRAINSTORM_MODEL_ID", "deepseek-chat")).strip()

    try:
        provider, model = create_ai_model(model_id=model_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    instructions = (
        "Você é especialista em UX de onboarding para software clínico.\n"
        "Gere perguntas frequentes objetivas e úteis para o usuário final.\n"
        "Responda EXCLUSIVAMENTE em JSON válido, no formato:\n"
        '[{"question":"...","answer":"..."}]\n'
        "Sem markdown, sem comentários, sem texto extra."
    )

    prompt = (
        f"Etapa: {step} - {meta['title']}\n"
        f"Contexto da etapa: {meta['guidance']}\n"
        f"Objetivo adicional: {goal or 'Gerar FAQ prática para reduzir dúvidas na etapa.'}\n"
        f"Quantidade: {count}\n"
        "Evite duplicar perguntas já existentes:\n"
        + ("\n".join([f"- {question}" for question in existing_questions]) if existing_questions else "- (nenhuma fornecida)")
    )

    try:
        agent = Agent(
            model=model,
            description="Brainstorm de FAQ de onboarding.",
            instructions=[instructions],
            markdown=False,
        )
        response = await run_sync_with_deadline(
            operation="Admin.onboarding_faq_brainstorm",
            fn=agent.run,
            args=(prompt,),
        )
        raw_output = str(getattr(response, "content", "") or "").strip()
        suggestions = _extract_json_array(raw_output)[:count]
        if not suggestions:
            raise ValueError("Não foi possível interpretar sugestões válidas em JSON.")
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao gerar brainstorming: {exc}")

    return {
        "step": step,
        "title": meta["title"],
        "guidance": meta["guidance"],
        "model_id": model_id,
        "provider": provider,
        "suggestions": suggestions,
    }


@router.put("/onboarding-faq/{item_id}")
async def update_onboarding_faq_item(
    item_id: str,
    payload: AdminOnboardingFaqUpdatePayload,
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    normalized_item_id = item_id.strip()
    if not normalized_item_id:
        raise HTTPException(status_code=400, detail="item_id inválido.")

    doc_ref = firebase_service.db.collection(ONBOARDING_FAQ_COLLECTION).document(normalized_item_id)
    existing_doc = doc_ref.get()
    if not existing_doc.exists:
        raise HTTPException(status_code=404, detail="Item de FAQ não encontrado.")

    existing_data = existing_doc.to_dict() or {}
    current_step = _safe_onboarding_step(int(existing_data.get("step") or 1))
    current_status = str(existing_data.get("status") or "draft")
    current_question = str(existing_data.get("question") or "").strip()
    current_answer = str(existing_data.get("answer") or "").strip()
    current_order = int(existing_data.get("order") or 0)
    current_aliases = _normalize_aliases(existing_data.get("aliases") if isinstance(existing_data.get("aliases"), list) else [])
    current_title = str(existing_data.get("title") or "").strip()
    current_guidance = str(existing_data.get("guidance") or "").strip()
    current_source = str(existing_data.get("source") or "manual").strip() or "manual"

    next_step = _safe_onboarding_step(payload.step) if payload.step is not None else current_step
    next_status = _normalize_faq_status(payload.status) if payload.status is not None else _normalize_faq_status(current_status)
    next_question = payload.question.strip() if payload.question is not None else current_question
    next_answer = (payload.answer or "").strip() if payload.answer is not None else current_answer
    next_aliases = _normalize_aliases(payload.aliases) if payload.aliases is not None else current_aliases
    step_changed = next_step != current_step
    next_order = payload.order if payload.order is not None else (_faq_order_for_new_item(next_step) if step_changed else current_order)

    if not next_question:
        raise HTTPException(status_code=400, detail="Pergunta é obrigatória.")
    if next_status == "active" and not next_answer:
        raise HTTPException(status_code=400, detail="Resposta é obrigatória para status active.")

    meta = _default_onboarding_meta(next_step)
    next_title = payload.title.strip() if payload.title is not None else (current_title or meta["title"])
    next_guidance = payload.guidance.strip() if payload.guidance is not None else (current_guidance or meta["guidance"])
    next_source = payload.source.strip() if payload.source is not None else current_source

    now = datetime.now(timezone.utc)
    update_data = {
        "step": next_step,
        "status": next_status,
        "question": next_question,
        "answer": next_answer,
        "aliases": next_aliases,
        "order": int(next_order),
        "title": next_title,
        "guidance": next_guidance,
        "source": next_source or "manual",
        "normalized_question": _normalize_faq_text(next_question),
        "updated_at": now,
        "updated_by": user.get("uid", "owner"),
    }
    doc_ref.set(update_data, merge=True)
    return {
        "message": "Pergunta do onboarding FAQ atualizada com sucesso.",
        "item": _faq_doc_to_payload(doc_ref.get()),
    }


@router.get("/orb-config")
async def get_orb_config(owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    return load_orb_branding_config()


@router.post("/orb-config")
async def update_orb_config(
    payload: Dict[str, Any] = Body(...),
    owner: bool = Depends(is_owner),
    user: Dict[str, Any] = Depends(get_current_user),
):
    _ensure_owner(owner)
    return save_orb_branding_config(payload, user.get("uid", "owner"))


@router.get("/whatsapp/auth-instance/status")
async def get_auth_whatsapp_status(owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    instance_name = _auth_whatsapp_instance_name()
    if not instance_name:
        return {
            "configured": False,
            "connected": False,
            "state": "not_configured",
            "instance_name": None,
            "exists": False,
        }

    result = await whatsapp_service.get_instance_status(instance_name)
    if "error" in result:
        if _is_not_found(result):
            return {
                "configured": True,
                "connected": False,
                "state": "closed",
                "instance_name": instance_name,
                "exists": False,
            }
        status_code, detail = humanize_whatsapp_error(result, operation="status")
        raise HTTPException(status_code=status_code, detail=detail)

    state = result.get("instance", {}).get("state", "unknown")
    return {
        "configured": True,
        "connected": state == "open",
        "state": state,
        "instance_name": instance_name,
        "exists": True,
    }


@router.post("/whatsapp/auth-instance/connect")
async def connect_auth_whatsapp(owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    instance_name = _auth_whatsapp_instance_name()
    if not instance_name:
        raise HTTPException(
            status_code=400,
            detail="AUTH_WHATSAPP_INSTANCE_NAME não configurado no backend.",
        )

    create_result = await whatsapp_service.create_instance(instance_name)
    create_failed = "error" in create_result and not _is_already_exists(create_result)

    status = await whatsapp_service.get_instance_status(instance_name)
    if "error" in status and not _is_not_found(status):
        status_code, detail = humanize_whatsapp_error(status, operation="status")
        raise HTTPException(status_code=status_code, detail=detail)

    if "error" not in status and status.get("instance", {}).get("state") == "open":
        return {
            "configured": True,
            "connected": True,
            "state": "open",
            "instance_name": instance_name,
            "message": "WhatsApp de autenticação já está conectado.",
        }

    qr_result = await whatsapp_service.get_qr_code(instance_name)
    if "error" in qr_result:
        if create_failed:
            status_code, detail = humanize_whatsapp_error(create_result, operation="connect")
            raise HTTPException(status_code=status_code, detail=detail)
        status_code, detail = humanize_whatsapp_error(qr_result, operation="connect")
        raise HTTPException(status_code=status_code, detail=detail)

    return {
        "configured": True,
        "connected": False,
        "state": "pending",
        "instance_name": instance_name,
        **normalize_qr_payload(qr_result),
    }


@router.post("/whatsapp/auth-instance/disconnect")
async def disconnect_auth_whatsapp(owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    instance_name = _auth_whatsapp_instance_name()
    if not instance_name:
        raise HTTPException(
            status_code=400,
            detail="AUTH_WHATSAPP_INSTANCE_NAME não configurado no backend.",
        )

    result = await whatsapp_service.logout_instance(instance_name)
    if "error" in result and not _is_not_found(result):
        status_code, detail = humanize_whatsapp_error(result, operation="disconnect")
        raise HTTPException(status_code=status_code, detail=detail)

    return {
        "configured": True,
        "connected": False,
        "state": "closed",
        "instance_name": instance_name,
        "message": "WhatsApp de autenticação desconectado.",
    }


class AgentOSTokenResponse(BaseModel):
    token: str
    expires_at: str
    base_url: Optional[str] = None


@router.post("/agentos/token")
async def get_agentos_token(owner: bool = Depends(is_owner)):
    """
    Generate a secure token for accessing the AgentOS console.
    
    This endpoint creates a time-limited JWT-like token that grants access
    to the AgentOS admin interface. The token is signed with a secret key
    and includes expiration information.
    """
    _ensure_owner(owner)
    
    # Get AgentOS configuration from environment
    base_url = os.getenv("AGENTOS_BASE_URL", "").strip() or None
    api_url = os.getenv("AGENTOS_API_URL", "").strip() or None
    
    if not base_url and not api_url:
        raise HTTPException(
            status_code=400,
            detail="AgentOS not configured. Set AGENTOS_BASE_URL or AGENTOS_API_URL environment variable.",
        )
    
    # Generate a secure random token
    token_secret = os.getenv("AGENTOS_TOKEN_SECRET", "").strip()
    if not token_secret:
        # Generate a random secret if not configured (in production, this should be set explicitly)
        token_secret = base64.urlsafe_b64encode(os.urandom(32)).decode('utf-8')
    
    # Create token payload with expiration
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=24)  # Token valid for 24 hours
    
    # Generate token using HMAC-SHA256
    payload_data = {
        "sub": "admin",
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
        "scope": "agentos:admin",
    }
    payload_json = json.dumps(payload_data, sort_keys=True)
    
    # Create signature
    signature = hmac.new(
        token_secret.encode('utf-8'),
        payload_json.encode('utf-8'),
        hashlib.sha256
    ).digest()
    
    # Encode token parts
    payload_b64 = base64.urlsafe_b64encode(payload_json.encode('utf-8')).decode('utf-8').rstrip('=')
    signature_b64 = base64.urlsafe_b64encode(signature).decode('utf-8').rstrip('=')
    
    # Format: payload.signature (simplified token format)
    token = f"{payload_b64}.{signature_b64}"
    
    return AgentOSTokenResponse(
        token=token,
        expires_at=expires_at.isoformat(),
        base_url=base_url or api_url,
    )
