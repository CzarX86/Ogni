import os
from typing import Any, Dict, List, Optional

from app.services.auth import _BOOTSTRAP_OWNER_EMAILS as _AUTH_BOOTSTRAP_OWNER_EMAILS


def _normalized_csv_env(name: str) -> List[str]:
    raw = os.getenv(name, "")
    if raw is None:
        raw = ""

    normalized: List[str] = []
    for chunk in raw.replace(";", ",").split(","):
        value = chunk.strip()
        if value and value not in normalized:
            normalized.append(value)
    return normalized


def _normalized_shared_uids() -> List[str]:
    explicit = _normalized_csv_env("WHATSAPP_SHARED_INSTANCE_UIDS")
    if explicit:
        return explicit
    # Backwards-compatible fallback to an existing owner-UID allowlist.
    return _normalized_csv_env("PERSPECTIVE_OWNER_UIDS")


def _normalized_owner_emails() -> List[str]:
    normalized: List[str] = []
    for email in _AUTH_BOOTSTRAP_OWNER_EMAILS:
        value = str(email or "").strip().lower()
        if value and value not in normalized:
            normalized.append(value)
    return normalized


def is_shared_whatsapp_instance(uid: str, email: Optional[str] = None) -> bool:
    normalized_uid = str(uid or "").strip()
    if not normalized_uid:
        return False

    shared_uids = _normalized_shared_uids()
    if shared_uids:
        return normalized_uid in shared_uids

    owner_fallback_enabled = os.getenv("WHATSAPP_SHARED_OWNER_EMAIL_FALLBACK", "1") != "0"
    if not owner_fallback_enabled:
        return False

    normalized_email = str(email or "").strip().lower()
    return bool(normalized_email) and normalized_email in _normalized_owner_emails()


def resolve_whatsapp_instance_name_for_uid(uid: str) -> str:
    normalized_uid = str(uid or "").strip()
    shared_instance = os.getenv("AUTH_WHATSAPP_INSTANCE_NAME", "").strip()
    if normalized_uid and shared_instance and is_shared_whatsapp_instance(normalized_uid):
        return shared_instance
    return f"tenant_{normalized_uid}"


def resolve_whatsapp_instance_name_for_user(
    user: Optional[Dict[str, Any]],
    *,
    fallback_uid: Optional[str] = None,
) -> str:
    uid = ""
    email = ""
    if isinstance(user, dict):
        uid = str(user.get("uid") or "").strip()
        email = str(user.get("email") or "").strip().lower()
    if not uid:
        uid = str(fallback_uid or "").strip()

    shared_instance = os.getenv("AUTH_WHATSAPP_INSTANCE_NAME", "").strip()
    if uid and shared_instance and is_shared_whatsapp_instance(uid, email=email):
        return shared_instance
    return f"tenant_{uid}"
