from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Any, Dict, Optional
from datetime import datetime, timezone
import time
from pydantic import BaseModel, Field
from app.services.firebase import firebase_service
from app.services.auth import (
    get_psychologist_id,
    is_owner,
    get_current_user,
    get_roles_for_user,
    get_accountant_psychologist_ids,
)
from app.services.avatar_resolver import build_psychologist_avatar_fields
from app.models.schemas import Psychologist

router = APIRouter(prefix="/psychologists", tags=["psychologists"])


class OnboardingTelemetryPayload(BaseModel):
    event_name: str = Field(default="onboarding_submit_client", min_length=3, max_length=80)
    status: str = Field(default="success", min_length=2, max_length=24)
    duration_ms: int = Field(..., ge=0, le=3_600_000)
    step: Optional[int] = Field(default=None, ge=1, le=5)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = Field(default=None, max_length=500)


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
        "created_at": now,
        "updated_at": now,
    }
    firebase_service.db.collection("onboarding_telemetry").add(payload)


def _resolve_phone_fallback(user: Dict) -> Optional[str]:
    phone_from_token = user.get("phone_number")
    if isinstance(phone_from_token, str) and phone_from_token.strip():
        return phone_from_token.strip()

    uid = user.get("uid")
    if not uid:
        return None

    docs = firebase_service.db.collection("auth_phone_identities").where("uid", "==", uid).limit(1).stream()
    for doc in docs:
        data = doc.to_dict() or {}
        phone = data.get("phone")
        if isinstance(phone, str) and phone.strip():
            return phone.strip()
    return None


@router.get("/me/notifications")
async def list_my_notifications(
    limit: int = Query(20, ge=1, le=100),
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Returns latest system notifications for the authenticated psychologist.
    """
    docs = [
        doc.to_dict()
        for doc in firebase_service.db.collection("clinic_notifications")
        .where("tenant_id", "==", psychologist_id)
        .limit(limit)
        .stream()
    ]
    docs.sort(
        key=lambda item: item.get("created_at").timestamp()
        if hasattr(item.get("created_at"), "timestamp")
        else 0,
        reverse=True,
    )
    return docs[:limit]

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

@router.get("/me", response_model=Psychologist)
async def get_me(user: Dict = Depends(get_current_user)):
    """
    Retrieves the full profile for the authenticated psychologist.
    """
    psychologist_id = user["uid"]
    psychologist = firebase_service.get("psychologists", psychologist_id, Psychologist)
    phone_fallback = _resolve_phone_fallback(user)
    if not psychologist:
        avatar_fields = await build_psychologist_avatar_fields(
            payload={"email": user.get("email")},
            psychologist_id=psychologist_id,
            auth_user=user,
        )
        # Create a default psychologist profile if not exists
        default_profile = Psychologist(
            id=psychologist_id,
            email=user.get("email"),
            phone=phone_fallback,
            **avatar_fields,
            settings={
                "ai_model": "gpt-4o-mini",
                "ai_model_routing": {},
                "ai_ui_permissions": {"navigate": False, "click": False, "fill_form": False},
                "appointment_mode": "hybrid",
                "working_hours": {"start": "08:00", "end": "18:00"},
                "timezone": "America/Sao_Paulo",
                "consultation_duration_minutes": 50,
                "availability": {}
            }
        )
        firebase_service.update("psychologists", psychologist_id, default_profile.model_dump(), user_id=psychologist_id)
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
        firebase_service.update("psychologists", psychologist_id, avatar_fields, user_id=psychologist_id)
        refreshed = firebase_service.get("psychologists", psychologist_id, Psychologist)
        if refreshed:
            if has_phone_update:
                firebase_service.update("psychologists", psychologist_id, {"phone": phone_fallback}, user_id=psychologist_id)
                refreshed = firebase_service.get("psychologists", psychologist_id, Psychologist)
            return refreshed
    if has_phone_update:
        firebase_service.update("psychologists", psychologist_id, {"phone": phone_fallback}, user_id=psychologist_id)
        refreshed = firebase_service.get("psychologists", psychologist_id, Psychologist)
        if refreshed:
            return refreshed
    return psychologist

@router.get("/settings")
async def get_settings(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Retrieves the settings for the authenticated psychologist.
    """
    psychologist = firebase_service.get("psychologists", psychologist_id, Psychologist)
    if not psychologist or not psychologist.settings:
        return {
            "ai_model": "gpt-4o-mini",
            "ai_model_routing": {},
            "ai_ui_permissions": {"navigate": False, "click": False, "fill_form": False},
            "appointment_mode": "hybrid",
            "working_hours": {"start": "08:00", "end": "18:00"},
            "timezone": "America/Sao_Paulo",
            "consultation_duration_minutes": 50,
            "availability": {}
        }
    
    return psychologist.settings

@router.get("/subscription")
async def get_subscription(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Retrieves subscription details for the authenticated psychologist.
    """
    psychologist = firebase_service.get("psychologists", psychologist_id, Psychologist)
    if not psychologist or not psychologist.subscription:
        return {
            "plan_name": "Plano Professional",
            "status": "inactive",
            "billing_cycle": "monthly",
            "amount": 0.0,
            "currency": "BRL",
            "started_at": None,
            "next_billing_date": None,
            "trial_ends_at": None,
            "cancel_at_period_end": False,
            "payment_method_brand": None,
            "payment_method_last4": None,
            "customer_portal_url": None
        }

    return psychologist.subscription

@router.post("/settings")
async def update_settings(settings: Dict, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Updates the settings for the authenticated psychologist.
    """
    psychologist = firebase_service.get("psychologists", psychologist_id, Psychologist)
    existing_settings = psychologist.settings.model_dump() if psychologist and psychologist.settings else {}
    new_settings = {**existing_settings, **settings}
    firebase_service.update("psychologists", psychologist_id, {"settings": new_settings}, user_id=psychologist_id)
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
    started = time.perf_counter()
    psychologist_id = user["uid"]
    setup_completed = bool(profile_data.get("setup_completed"))
    step = 5 if setup_completed else None

    try:
        existing = firebase_service.get("psychologists", psychologist_id, Psychologist)
        avatar_fields = await build_psychologist_avatar_fields(
            payload=profile_data,
            psychologist_id=psychologist_id,
            existing=existing.model_dump() if existing else {},
            auth_user=user,
            allow_whatsapp_lookup=not defer_avatar_refresh,
        )
        payload = {**profile_data, **avatar_fields}
        if not payload.get("email") and user.get("email"):
            payload["email"] = user.get("email")

        # This will merge the provided fields into the psychologist document
        firebase_service.update("psychologists", psychologist_id, payload, user_id=psychologist_id)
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
    psychologist_id = user["uid"]
    existing = firebase_service.get("psychologists", psychologist_id, Psychologist)
    if not existing:
        raise HTTPException(status_code=404, detail="Psychologist profile not found")

    avatar_fields = await build_psychologist_avatar_fields(
        payload={},
        psychologist_id=psychologist_id,
        existing=existing.model_dump(),
        auth_user=user,
        force_refresh_whatsapp=True,
    )
    firebase_service.update("psychologists", psychologist_id, avatar_fields, user_id=psychologist_id)
    refreshed = firebase_service.get("psychologists", psychologist_id, Psychologist)
    if not refreshed:
        raise HTTPException(status_code=500, detail="Failed to refresh profile avatar")
    return refreshed
