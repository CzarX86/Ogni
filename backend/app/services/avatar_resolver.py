import hashlib
from typing import Any, Dict, Optional

from app.services.whatsapp_service import whatsapp_service


def _digits_only(value: Optional[str]) -> str:
    return "".join(ch for ch in (value or "") if ch.isdigit())


def _normalize_phone_br(phone: Optional[str]) -> Optional[str]:
    digits = _digits_only(phone)
    if not digits:
        return None
    if len(digits) in (10, 11):
        digits = f"55{digits}"
    return digits


def _gravatar_from_email(email: Optional[str]) -> Optional[str]:
    normalized = (email or "").strip().lower()
    if not normalized:
        return None
    digest = hashlib.md5(normalized.encode("utf-8")).hexdigest()
    return f"https://www.gravatar.com/avatar/{digest}?d=identicon&s=256"


def _pick_avatar_url(
    custom_url: Optional[str],
    whatsapp_url: Optional[str],
    email_url: Optional[str],
) -> tuple[Optional[str], str]:
    if custom_url:
        return custom_url, "manual"
    if whatsapp_url:
        return whatsapp_url, "whatsapp"
    if email_url:
        return email_url, "email"
    return None, "none"


async def build_patient_avatar_fields(
    payload: Dict[str, Any],
    psychologist_id: str,
    existing: Optional[Dict[str, Any]] = None,
    force_refresh_whatsapp: bool = False,
    allow_whatsapp_lookup: bool = True,
) -> Dict[str, Any]:
    existing = existing or {}
    merged = {**existing, **payload}

    custom_url = merged.get("avatar_custom_url")
    email = merged.get("email")
    phone = merged.get("phone")

    email_avatar_url = _gravatar_from_email(email)
    whatsapp_avatar_url = merged.get("avatar_whatsapp_url")

    existing_phone = existing.get("phone")
    should_refresh_whatsapp = bool(
        allow_whatsapp_lookup
        and
        _normalize_phone_br(phone)
        and (
            force_refresh_whatsapp
            or not whatsapp_avatar_url
            or _normalize_phone_br(phone) != _normalize_phone_br(existing_phone)
        )
    )

    if should_refresh_whatsapp:
        try:
            result = await whatsapp_service.fetch_profile_picture_url(
                instance_name=f"tenant_{psychologist_id}",
                number=phone or "",
            )
            fetched_url = result.get("url")
            if isinstance(fetched_url, str) and fetched_url.strip():
                whatsapp_avatar_url = fetched_url.strip()
        except Exception:
            pass

    if "phone" in payload and not _normalize_phone_br(phone):
        whatsapp_avatar_url = None
    if "email" in payload and not email:
        email_avatar_url = None
    if "avatar_custom_url" in payload and not payload.get("avatar_custom_url"):
        custom_url = None

    avatar_url, avatar_source = _pick_avatar_url(custom_url, whatsapp_avatar_url, email_avatar_url)
    return {
        "avatar_custom_url": custom_url,
        "avatar_whatsapp_url": whatsapp_avatar_url,
        "avatar_email_url": email_avatar_url,
        "avatar_url": avatar_url,
        "avatar_source": avatar_source,
    }


async def build_psychologist_avatar_fields(
    payload: Dict[str, Any],
    psychologist_id: str,
    existing: Optional[Dict[str, Any]] = None,
    auth_user: Optional[Dict[str, Any]] = None,
    force_refresh_whatsapp: bool = False,
    allow_whatsapp_lookup: bool = True,
) -> Dict[str, Any]:
    existing = existing or {}
    auth_user = auth_user or {}
    merged = {**existing, **payload}

    custom_url = merged.get("avatar_custom_url")
    phone = merged.get("phone")
    email = merged.get("email") or auth_user.get("email")
    token_picture = auth_user.get("picture")

    email_avatar_url = None
    if isinstance(token_picture, str) and token_picture.strip():
        email_avatar_url = token_picture.strip()
    else:
        email_avatar_url = _gravatar_from_email(email)

    whatsapp_avatar_url = merged.get("avatar_whatsapp_url")
    existing_phone = existing.get("phone")
    should_refresh_whatsapp = bool(
        allow_whatsapp_lookup
        and
        _normalize_phone_br(phone)
        and (
            force_refresh_whatsapp
            or not whatsapp_avatar_url
            or _normalize_phone_br(phone) != _normalize_phone_br(existing_phone)
        )
    )

    if should_refresh_whatsapp:
        try:
            result = await whatsapp_service.fetch_profile_picture_url(
                instance_name=f"tenant_{psychologist_id}",
                number=phone or "",
            )
            fetched_url = result.get("url")
            if isinstance(fetched_url, str) and fetched_url.strip():
                whatsapp_avatar_url = fetched_url.strip()
        except Exception:
            pass

    if "phone" in payload and not _normalize_phone_br(phone):
        whatsapp_avatar_url = None
    if "avatar_custom_url" in payload and not payload.get("avatar_custom_url"):
        custom_url = None

    avatar_url, avatar_source = _pick_avatar_url(custom_url, whatsapp_avatar_url, email_avatar_url)
    return {
        "avatar_custom_url": custom_url,
        "avatar_whatsapp_url": whatsapp_avatar_url,
        "avatar_email_url": email_avatar_url,
        "avatar_url": avatar_url,
        "avatar_source": avatar_source,
    }
