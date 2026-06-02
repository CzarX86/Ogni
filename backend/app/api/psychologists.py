from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Any, Dict, Optional, List
from datetime import datetime, timezone
import time
from pydantic import BaseModel, Field
from app.services.supabase import get_supabase_client
from app.services.auth import (
    get_psychologist_id,
    is_owner,
    get_current_user,
    get_roles_for_user,
    get_accountant_psychologist_ids,
    resolve_finance_scope_for_user,
)
from app.services.avatar_resolver import build_psychologist_avatar_fields
from app.services.billing_catalog import apply_plan_defaults
from app.models.schemas import Psychologist, PsychologistSettings

router = APIRouter(prefix="/psychologists", tags=["psychologists"])
SUPPORTED_UI_PERSPECTIVES = {"owner", "psychologist", "patient", "accountant"}


def _sanitize_psychologist_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sanitize raw database row before constructing a Psychologist model.
    Converts empty-string scalar fields to None to avoid Pydantic validation errors
    (e.g. EmailStr rejecting '').
    """
    sanitized = dict(data)
    for key in ("email", "phone", "crp", "bio", "name"):
        value = sanitized.get(key)
        if isinstance(value, str) and not value.strip():
            sanitized[key] = None
    return sanitized


def _default_ui_preferences() -> Dict[str, Any]:
    return {
        "themeMode": "soft-modern",
        "orbStyle": "liquid",
        "orbPosition": "navbar",
        "orbFloatingDesktop": None,
        "density": "comfortable",
        "sidebarCollapsed": False,
        "preferredPerspective": "psychologist",
    }


def _normalize_ui_preferences(raw: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    defaults = _default_ui_preferences()
    source = raw if isinstance(raw, dict) else {}

    orb_style = "rorschach" if str(source.get("orbStyle") or "").strip().lower() == "rorschach" else "liquid"
    orb_position = "bottom-right" if str(source.get("orbPosition") or "").strip().lower() == "bottom-right" else "navbar"
    density_raw = str(source.get("density") or "").strip().lower()
    density = density_raw if density_raw in {"compact", "comfortable", "spacious"} else "comfortable"

    preferred_raw = str(source.get("preferredPerspective") or "").strip().lower()
    preferred = preferred_raw if preferred_raw in SUPPORTED_UI_PERSPECTIVES else defaults["preferredPerspective"]

    floating_desktop: Optional[Dict[str, Any]] = None
    floating_raw = source.get("orbFloatingDesktop")
    if isinstance(floating_raw, dict):
        edge = str(floating_raw.get("edge") or "").strip().lower()
        try:
            offset_y = float(floating_raw.get("offsetY"))
        except Exception:
            offset_y = None
        if edge in {"left", "right"} and offset_y is not None and 0.0 <= offset_y <= 1.0:
            floating_desktop = {"edge": edge, "offsetY": offset_y}

    return {
        "themeMode": str(source.get("themeMode") or defaults["themeMode"]),
        "orbStyle": orb_style,
        "orbPosition": orb_position,
        "orbFloatingDesktop": floating_desktop,
        "density": density,
        "sidebarCollapsed": bool(source.get("sidebarCollapsed")),
        "preferredPerspective": preferred,
    }


def _normalize_perspective(value: Optional[str], fallback: str = "psychologist") -> str:
    normalized = str(value or fallback).strip().lower()
    if normalized not in SUPPORTED_UI_PERSPECTIVES:
        return fallback
    return normalized


def _resolve_allowed_perspective_for_user(user: Dict[str, Any], requested: Optional[str]) -> str:
    normalized_requested = _normalize_perspective(requested)
    roles = get_roles_for_user(user)
    if "owner" in roles:
        return normalized_requested
    if "accountant" in roles:
        return "accountant"
    return "psychologist"


def _get_psychologist_raw(psychologist_id: str) -> Dict[str, Any]:
    supabase = get_supabase_client()
    result = supabase.table("psychologists").select("*").eq("id", psychologist_id).execute()
    if not result.data:
        return {}
    return result.data[0] or {}


def _default_settings_payload() -> Dict[str, Any]:
    return PsychologistSettings().model_dump()


def _deep_merge_dict(base: Dict[str, Any], patch: Dict[str, Any]) -> Dict[str, Any]:
    result = dict(base)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge_dict(result[key], value)
        else:
            result[key] = value
    return result


class OnboardingTelemetryPayload(BaseModel):
    event_name: str = Field(default="onboarding_submit_client", min_length=3, max_length=80)
    status: str = Field(default="success", min_length=2, max_length=24)
    duration_ms: int = Field(..., ge=0, le=3_600_000)
    step: Optional[int] = Field(default=None, ge=1, le=5)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = Field(default=None, max_length=500)


class AssistantTaskSyncPayload(BaseModel):
    tasks: List[Dict[str, Any]] = Field(default_factory=list)


ASSISTANT_TASKS_TABLE = "assistant_task_snapshots"
MAX_ASSISTANT_TASKS = 40
MAX_ASSISTANT_TASK_HISTORY = 80
ALLOWED_ASSISTANT_TASK_TYPES = {"reschedule_negotiation", "cancel_now_reschedule_later", "generic"}
ALLOWED_ASSISTANT_TASK_STATUSES = {"queued", "in_progress", "completed", "failed", "canceled"}
ALLOWED_ASSISTANT_TASK_HISTORY_TYPES = {"created", "status", "update", "summary", "title"}


def _safe_text(value: Any, *, max_len: int = 500, fallback: str = "") -> str:
    if value is None:
        return fallback
    text = str(value).strip()
    if not text:
        return fallback
    return text[:max_len]


def _safe_iso_datetime(value: Any, *, fallback: Optional[str] = None) -> str:
    if isinstance(value, str):
        raw = value.strip()
        if raw:
            try:
                parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
                return parsed.isoformat()
            except Exception:
                pass
    return fallback or datetime.now(timezone.utc).isoformat()


def _normalize_assistant_history_entry(raw: Any, *, now_iso: str) -> Optional[Dict[str, Any]]:
    if not isinstance(raw, dict):
        return None

    message = _safe_text(raw.get("message"), max_len=1000)
    if not message:
        return None

    history_type = _safe_text(raw.get("type"), max_len=24, fallback="update").lower()
    if history_type not in ALLOWED_ASSISTANT_TASK_HISTORY_TYPES:
        history_type = "update"

    status = _safe_text(raw.get("status"), max_len=24).lower()
    normalized_status = status if status in ALLOWED_ASSISTANT_TASK_STATUSES else None

    return {
        "id": _safe_text(raw.get("id"), max_len=80, fallback=f"hist_{int(datetime.now(timezone.utc).timestamp() * 1000)}"),
        "type": history_type,
        "message": message,
        "status": normalized_status,
        "at": _safe_iso_datetime(raw.get("at"), fallback=now_iso),
    }


def _normalize_assistant_task(raw: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(raw, dict):
        return None

    task_id = _safe_text(raw.get("id"), max_len=80)
    title = _safe_text(raw.get("title"), max_len=220)
    if not task_id or not title:
        return None

    now_iso = datetime.now(timezone.utc).isoformat()
    task_type = _safe_text(raw.get("type"), max_len=48, fallback="generic").lower()
    if task_type not in ALLOWED_ASSISTANT_TASK_TYPES:
        task_type = "generic"

    status = _safe_text(raw.get("status"), max_len=24, fallback="queued").lower()
    if status not in ALLOWED_ASSISTANT_TASK_STATUSES:
        status = "queued"

    created_at = _safe_iso_datetime(raw.get("createdAt"), fallback=now_iso)
    updated_at = _safe_iso_datetime(raw.get("updatedAt"), fallback=created_at)
    latest_update = _safe_text(
        raw.get("latestUpdate"),
        max_len=1200,
        fallback="Tarefa designada para a assistente.",
    )
    summary = _safe_text(raw.get("summary"), max_len=4000)

    history_raw = raw.get("history")
    normalized_history: List[Dict[str, Any]] = []
    if isinstance(history_raw, list):
        for entry in history_raw[:MAX_ASSISTANT_TASK_HISTORY]:
            normalized_entry = _normalize_assistant_history_entry(entry, now_iso=now_iso)
            if normalized_entry:
                normalized_history.append(normalized_entry)

    normalized_history.sort(key=lambda item: item.get("at") or "")
    if not normalized_history:
        normalized_history = [
            {
                "id": f"hist_{task_id}_created",
                "type": "created",
                "message": latest_update,
                "status": status,
                "at": created_at,
            }
        ]
        if summary and summary != latest_update:
            normalized_history.append(
                {
                    "id": f"hist_{task_id}_summary",
                    "type": "summary",
                    "message": summary,
                    "status": status,
                    "at": updated_at,
                }
            )

    return {
        "id": task_id,
        "type": task_type,
        "title": title,
        "status": status,
        "isUnread": bool(raw.get("isUnread")),
        "patientName": _safe_text(raw.get("patientName"), max_len=180) or None,
        "appointmentId": _safe_text(raw.get("appointmentId"), max_len=120) or None,
        "latestUpdate": latest_update,
        "summary": summary or None,
        "history": normalized_history,
        "createdAt": created_at,
        "updatedAt": updated_at,
    }


def _sort_assistant_tasks(tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(tasks, key=lambda item: item.get("updatedAt") or item.get("createdAt") or "", reverse=True)


def _log_onboarding_telemetry(
    *,
    tenant_id: str,
    user_id: str,
    event_name: str,
    status: str,
    duration_ms: int,
    step: Optional[int] = None,
    metadata: Optional[Dict[str, Any]] = None,
    error: Optional[str] = None,
) -> None:
    supabase = get_supabase_client()
    now = datetime.now(timezone.utc)
    payload: Dict[str, Any] = {
        "tenant_id": tenant_id,
        "user_id": user_id,
        "event_name": (event_name or "onboarding_submit").strip()[:80],
        "status": (status or "unknown").strip().lower()[:24],
        "duration_ms": max(0, int(duration_ms)),
        "step": step,
        "metadata": metadata or {},
        "error": (error or "").strip()[:500] or None,
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
    }
    supabase.table("onboarding_telemetry").insert(payload).execute()


def _resolve_phone_fallback(user: Dict) -> Optional[str]:
    """Resolve phone from JWT claims (phone or phone_number)."""
    for key in ("phone", "phone_number"):
        val = user.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


@router.get("/me/notifications")
async def list_my_notifications(
    limit: int = Query(20, ge=1, le=100),
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Returns latest system notifications for the authenticated psychologist.
    """
    supabase = get_supabase_client()
    result = supabase.table("clinic_notifications").select("*").eq("tenant_id", psychologist_id).order("created_at", desc=True).limit(limit).execute()
    return result.data or []


@router.get("/permissions")
async def get_permissions(
    user: Dict = Depends(get_current_user),
    is_system_owner: bool = Depends(is_owner)
):
    """
    Returns security permissions for the current user.
    """
    roles = get_roles_for_user(user, owner=is_system_owner)
    is_accountant = "accountant" in roles
    return {
        "is_owner": is_system_owner,
        "is_accountant": is_accountant,
        "roles": roles,
        "accountant_psychologist_ids": get_accountant_psychologist_ids(user) if is_accountant else []
    }


@router.get("/me/assistant-tasks")
async def get_my_assistant_tasks(psychologist_id: str = Depends(get_psychologist_id)):
    supabase = get_supabase_client()
    result = supabase.table(ASSISTANT_TASKS_TABLE).select("*").eq("psychologist_id", psychologist_id).limit(1).execute()
    if not result.data:
        return {"tasks": [], "updated_at": None}

    data = result.data[0]
    raw_tasks = data.get("tasks") if isinstance(data.get("tasks"), list) else []
    normalized_tasks = [
        item
        for item in (_normalize_assistant_task(task) for task in raw_tasks[:MAX_ASSISTANT_TASKS * 2])
        if item
    ]
    normalized_tasks = _sort_assistant_tasks(normalized_tasks)[:MAX_ASSISTANT_TASKS]
    return {
        "tasks": normalized_tasks,
        "updated_at": data.get("updated_at"),
    }


@router.post("/me/assistant-tasks")
async def sync_my_assistant_tasks(
    payload: AssistantTaskSyncPayload,
    psychologist_id: str = Depends(get_psychologist_id),
):
    supabase = get_supabase_client()
    normalized_tasks = [
        item
        for item in (_normalize_assistant_task(task) for task in payload.tasks[:MAX_ASSISTANT_TASKS * 2])
        if item
    ]
    normalized_tasks = _sort_assistant_tasks(normalized_tasks)[:MAX_ASSISTANT_TASKS]
    now = datetime.now(timezone.utc)

    existing = supabase.table(ASSISTANT_TASKS_TABLE).select("created_at").eq("psychologist_id", psychologist_id).limit(1).execute()
    created_at = existing.data[0]["created_at"] if existing.data else now.isoformat()

    supabase.table(ASSISTANT_TASKS_TABLE).upsert(
        {
            "id": psychologist_id,
            "psychologist_id": psychologist_id,
            "tasks": normalized_tasks,
            "task_count": len(normalized_tasks),
            "created_at": created_at,
            "updated_at": now.isoformat(),
        },
        on_conflict="id",
    ).execute()
    return {"ok": True, "tasks": normalized_tasks, "updated_at": now.isoformat()}


@router.get("/me", response_model=Psychologist)
async def get_me(user: Dict = Depends(get_current_user)):
    """
    Retrieves the full profile for the authenticated psychologist.
    """
    supabase = get_supabase_client()
    psychologist_id = user["uid"]

    result = supabase.table("psychologists").select("*").eq("id", psychologist_id).execute()
    psychologist = Psychologist(**_sanitize_psychologist_data(result.data[0])) if result.data else None

    phone_fallback = _resolve_phone_fallback(user)
    if not psychologist:
        # Fallback: lookup by email (handles MOCK_AUTH UID mismatch)
        user_email = user.get("email")
        if user_email:
            email_result = supabase.table("psychologists") \
                .select("*") \
                .eq("email", user_email) \
                .maybe_single() \
                .execute()
            if email_result.data:
                psychologist = Psychologist(**_sanitize_psychologist_data(email_result.data[0]))
                # Update avatar fields for the existing record
                avatar_fields = await build_psychologist_avatar_fields(
                    payload={},
                    psychologist_id=psychologist.id,
                    existing=psychologist.model_dump(),
                    auth_user=user,
                )
                has_avatar_updates = any(getattr(psychologist, key, None) != value for key, value in avatar_fields.items())
                if has_avatar_updates or phone_fallback:
                    update_payload = {}
                    if has_avatar_updates:
                        update_payload.update(avatar_fields)
                    if phone_fallback and not psychologist.phone:
                        update_payload["phone"] = phone_fallback
                    if update_payload:
                        supabase.table("psychologists").update(update_payload).eq("id", psychologist.id).execute()
                        refreshed = supabase.table("psychologists").select("*").eq("id", psychologist.id).execute()
                        if refreshed.data:
                            return Psychologist(**_sanitize_psychologist_data(refreshed.data[0]))
                return psychologist

        # No existing record found — create default psychologist profile
        avatar_fields = await build_psychologist_avatar_fields(
            payload={"email": user.get("email")},
            psychologist_id=psychologist_id,
            auth_user=user,
        )
        default_profile = Psychologist(
            id=psychologist_id,
            email=user.get("email"),
            phone=phone_fallback,
            **avatar_fields,
            settings=_default_settings_payload()
        )
        supabase.table("psychologists").insert(default_profile.model_dump(mode="json")).execute()
        return default_profile

    avatar_fields = await build_psychologist_avatar_fields(
        payload={},
        psychologist_id=psychologist_id,
        existing=psychologist.model_dump(),
        auth_user=user,
    )
    has_avatar_updates = any(getattr(psychologist, key, None) != value for key, value in avatar_fields.items())
    has_phone_update = bool(phone_fallback and not psychologist.phone)
    if has_avatar_updates:
        supabase.table("psychologists").update(avatar_fields).eq("id", psychologist_id).execute()
        refreshed_result = supabase.table("psychologists").select("*").eq("id", psychologist_id).execute()
        if refreshed_result.data:
            if has_phone_update:
                supabase.table("psychologists").update({"phone": phone_fallback}).eq("id", psychologist_id).execute()
                refreshed_result = supabase.table("psychologists").select("*").eq("id", psychologist_id).execute()
                if refreshed_result.data:
                    return Psychologist(**_sanitize_psychologist_data(refreshed_result.data[0]))
            return Psychologist(**_sanitize_psychologist_data(refreshed_result.data[0]))
    if has_phone_update:
        supabase.table("psychologists").update({"phone": phone_fallback}).eq("id", psychologist_id).execute()
        refreshed_result = supabase.table("psychologists").select("*").eq("id", psychologist_id).execute()
        if refreshed_result.data:
            return Psychologist(**_sanitize_psychologist_data(refreshed_result.data[0]))
    return psychologist


@router.get("/settings")
async def get_settings(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Retrieves the settings for the authenticated psychologist.
    """
    defaults = _default_settings_payload()
    raw_psychologist = _get_psychologist_raw(psychologist_id)
    raw_settings = raw_psychologist.get("settings")
    if not isinstance(raw_settings, dict):
        return defaults
    return _deep_merge_dict(defaults, raw_settings)


@router.get("/ui-preferences")
async def get_ui_preferences(
    perspective: str = Query(default="psychologist"),
    psychologist_id: Optional[str] = Query(default=None),
    user: Dict = Depends(get_current_user),
):
    normalized_perspective = _resolve_allowed_perspective_for_user(user, perspective)
    scope_psychologist_id = resolve_finance_scope_for_user(user, psychologist_id)
    raw_psychologist = _get_psychologist_raw(scope_psychologist_id)
    settings = raw_psychologist.get("settings") if isinstance(raw_psychologist.get("settings"), dict) else {}

    base_ui = _normalize_ui_preferences(settings.get("ui") if isinstance(settings, dict) else None)
    ui_by_perspective = settings.get("ui_by_perspective") if isinstance(settings, dict) else {}
    source_by_perspective = ui_by_perspective.get(normalized_perspective) if isinstance(ui_by_perspective, dict) else None

    perspective_ui = _normalize_ui_preferences(source_by_perspective or base_ui)
    # Always bind preferredPerspective to the requested bucket to avoid
    # cross-perspective overwrite loops in the frontend.
    perspective_ui["preferredPerspective"] = normalized_perspective

    return {
        "perspective": normalized_perspective,
        "scope_psychologist_id": scope_psychologist_id,
        "ui": perspective_ui,
    }


@router.post("/ui-preferences")
async def update_ui_preferences(
    payload: Dict[str, Any],
    perspective: str = Query(default="psychologist"),
    psychologist_id: Optional[str] = Query(default=None),
    user: Dict = Depends(get_current_user),
):
    supabase = get_supabase_client()
    normalized_perspective = _resolve_allowed_perspective_for_user(user, perspective)
    scope_psychologist_id = resolve_finance_scope_for_user(user, psychologist_id)
    raw_psychologist = _get_psychologist_raw(scope_psychologist_id)

    settings = raw_psychologist.get("settings") if isinstance(raw_psychologist.get("settings"), dict) else {}
    base_ui = _normalize_ui_preferences(settings.get("ui") if isinstance(settings, dict) else None)
    ui_by_perspective = settings.get("ui_by_perspective") if isinstance(settings.get("ui_by_perspective"), dict) else {}

    incoming_ui = payload.get("ui") if isinstance(payload.get("ui"), dict) else payload
    normalized_incoming_ui = _normalize_ui_preferences(incoming_ui if isinstance(incoming_ui, dict) else {})

    # Persist this payload in the bucket requested by the caller.
    preferred_perspective = normalized_perspective
    normalized_incoming_ui["preferredPerspective"] = preferred_perspective

    next_ui_by_perspective = dict(ui_by_perspective)
    next_ui_by_perspective[normalized_perspective] = normalized_incoming_ui

    # Keep `settings.ui` as the source for cross-app defaults + preferred perspective.
    merged_base_ui = {
        **base_ui,
        "preferredPerspective": preferred_perspective,
    }

    next_settings = {
        **settings,
        "ui": merged_base_ui,
        "ui_by_perspective": next_ui_by_perspective,
    }

    supabase.table("psychologists").update(
        {"settings": next_settings},
    ).eq("id", scope_psychologist_id).execute()

    return {
        "message": "UI preferences updated successfully",
        "perspective": normalized_perspective,
        "scope_psychologist_id": scope_psychologist_id,
        "ui": normalized_incoming_ui,
    }


@router.get("/subscription")
async def get_subscription(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Retrieves subscription details for the authenticated psychologist.
    """
    raw_psychologist = _get_psychologist_raw(psychologist_id)
    raw_subscription = raw_psychologist.get("subscription") if isinstance(raw_psychologist.get("subscription"), dict) else {}
    merged = apply_plan_defaults(raw_subscription)

    return {
        "plan_name": merged.get("plan_name") or "Plano Professional",
        "status": merged.get("status") or "inactive",
        "billing_cycle": merged.get("billing_cycle") or "monthly",
        "amount": float(merged.get("amount") or 0.0),
        "currency": merged.get("currency") or "BRL",
        "platform_plan_code": merged.get("platform_plan_code"),
        "payment_mode": merged.get("payment_mode") or "mock",
        "payment_fee_included": bool(merged.get("payment_fee_included")),
        "checkout_fee_percent": float(merged.get("checkout_fee_percent") or 0.0),
        "included_tokens_monthly": int(merged.get("included_tokens_monthly") or 0),
        "token_overage_unit_price": float(merged.get("token_overage_unit_price") or 0.0),
        "accountant_payout_fee_percent": float(merged.get("accountant_payout_fee_percent") or 0.0),
        "ai_feature_prices": merged.get("ai_feature_prices") or {},
        "started_at": raw_subscription.get("started_at"),
        "next_billing_date": raw_subscription.get("next_billing_date"),
        "trial_ends_at": raw_subscription.get("trial_ends_at"),
        "cancel_at_period_end": bool(raw_subscription.get("cancel_at_period_end")),
        "payment_method_brand": raw_subscription.get("payment_method_brand"),
        "payment_method_last4": raw_subscription.get("payment_method_last4"),
        "customer_portal_url": raw_subscription.get("customer_portal_url"),
    }


@router.post("/settings")
async def update_settings(settings: Dict, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Updates the settings for the authenticated psychologist.
    """
    supabase = get_supabase_client()
    raw_psychologist = _get_psychologist_raw(psychologist_id)
    existing_settings = raw_psychologist.get("settings") if isinstance(raw_psychologist.get("settings"), dict) else {}
    patch = settings if isinstance(settings, dict) else {}
    new_settings = _deep_merge_dict(existing_settings, patch)
    supabase.table("psychologists").update({"settings": new_settings}).eq("id", psychologist_id).execute()
    return {"message": "Settings updated successfully"}


@router.post("/profile")
async def update_profile(
    profile_data: Dict,
    defer_avatar_refresh: bool = Query(default=False),
    user: Dict = Depends(get_current_user),
):
    """
    Updates the top-level profile fields and/or settings.
    """
    supabase = get_supabase_client()
    started = time.perf_counter()
    psychologist_id = user["uid"]
    setup_completed = bool(profile_data.get("setup_completed"))
    step = 5 if setup_completed else None

    try:
        result = supabase.table("psychologists").select("*").eq("id", psychologist_id).execute()
        existing = Psychologist(**_sanitize_psychologist_data(result.data[0])) if result.data else None

        avatar_fields = await build_psychologist_avatar_fields(
            payload=profile_data,
            psychologist_id=psychologist_id,
            existing=existing.model_dump() if existing else {},
            auth_user=user,
            allow_whatsapp_lookup=not defer_avatar_refresh,
        )
        payload = {**profile_data, **avatar_fields}
        existing_email = (existing.email if existing else None) or payload.get("email")
        if not existing_email and user.get("email"):
            payload["email"] = user.get("email")

        # This will merge the provided fields into the psychologist document
        supabase.table("psychologists").update(payload).eq("id", psychologist_id).execute()

        # Sync phone to auth_phone_identities if changed (unified auth)
        new_phone = str(payload.get("phone") or "").strip()
        existing_phone = str(getattr(existing, "phone", "") or "").strip() if existing else ""
        if new_phone and new_phone != existing_phone:
            import hashlib
            phone_digest = hashlib.sha256(new_phone.encode("utf-8")).hexdigest()
            identity_id = f"phone_{phone_digest}"
            try:
                supabase.table("auth_phone_identities").upsert({
                    "identity_id": identity_id,
                    "uid": psychologist_id,
                    "phone": new_phone,
                    "provider": "email_profile_sync",
                    "verified_at": datetime.now(timezone.utc).isoformat(),
                    "last_login_at": datetime.now(timezone.utc).isoformat(),
                }).execute()
            except Exception:
                pass  # Non-fatal: identity sync can be repaired later

        duration_ms = int((time.perf_counter() - started) * 1000)

        if setup_completed:
            _log_onboarding_telemetry(
                tenant_id=psychologist_id,
                user_id=psychologist_id,
                event_name="onboarding_submit_backend_profile",
                status="success",
                duration_ms=duration_ms,
                step=step,
                metadata={
                    "defer_avatar_refresh": bool(defer_avatar_refresh),
                    "has_phone": bool(str(payload.get("phone") or "").strip()),
                    "has_ai_model": bool(str(((payload.get("settings") or {}).get("ai_model") or "")).strip()),
                },
            )

        return {"message": "Profile updated successfully", "duration_ms": duration_ms}
    except Exception as exc:
        duration_ms = int((time.perf_counter() - started) * 1000)
        if setup_completed:
            _log_onboarding_telemetry(
                tenant_id=psychologist_id,
                user_id=psychologist_id,
                event_name="onboarding_submit_backend_profile",
                status="error",
                duration_ms=duration_ms,
                step=step,
                metadata={"defer_avatar_refresh": bool(defer_avatar_refresh)},
                error=str(exc),
            )
        raise


@router.post("/onboarding/telemetry")
async def track_onboarding_telemetry(
    payload: OnboardingTelemetryPayload,
    user: Dict = Depends(get_current_user),
):
    psychologist_id = user["uid"]
    _log_onboarding_telemetry(
        tenant_id=psychologist_id,
        user_id=psychologist_id,
        event_name=payload.event_name,
        status=payload.status,
        duration_ms=payload.duration_ms,
        step=payload.step,
        metadata=payload.metadata,
        error=payload.error,
    )
    return {"ok": True}


@router.post("/me/avatar/refresh", response_model=Psychologist)
async def refresh_my_avatar(user: Dict = Depends(get_current_user)):
    """
    Reprocesses avatar sources for the authenticated psychologist.
    """
    supabase = get_supabase_client()
    psychologist_id = user["uid"]

    result = supabase.table("psychologists").select("*").eq("id", psychologist_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Psychologist profile not found")
    existing = Psychologist(**_sanitize_psychologist_data(result.data[0]))

    avatar_fields = await build_psychologist_avatar_fields(
        payload={},
        psychologist_id=psychologist_id,
        existing=existing.model_dump(),
        auth_user=user,
        force_refresh_whatsapp=True,
    )
    supabase.table("psychologists").update(avatar_fields).eq("id", psychologist_id).execute()
    refreshed_result = supabase.table("psychologists").select("*").eq("id", psychologist_id).execute()
    if not refreshed_result.data:
        raise HTTPException(status_code=500, detail="Failed to refresh profile avatar")
    return Psychologist(**_sanitize_psychologist_data(refreshed_result.data[0]))
