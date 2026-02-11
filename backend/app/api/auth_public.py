from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
import re
import secrets
import uuid
from typing import Optional

import httpx
from fastapi import APIRouter, HTTPException, Request
from firebase_admin import auth as firebase_auth
from pydantic import BaseModel, Field

from app.services.firebase import firebase_service
from app.services.rate_limiter import RateLimitExceeded, enforce_rate_limit
from app.services.whatsapp_dispatcher import whatsapp_dispatcher
from app.services.whatsapp_errors import extract_provider_error_message, humanize_whatsapp_error
from app.services.whatsapp_service import whatsapp_service


router = APIRouter(prefix="/auth", tags=["auth"])


class WhatsAppCodeRequest(BaseModel):
    phone: str = Field(..., min_length=8, max_length=25)
    purpose: str = Field(default="login")
    device_id: Optional[str] = Field(default=None, min_length=6, max_length=120)
    captcha_token: Optional[str] = Field(default=None, min_length=8, max_length=4000)


class WhatsAppCodeVerify(BaseModel):
    phone: str = Field(..., min_length=8, max_length=25)
    code: str = Field(..., min_length=4, max_length=12)
    purpose: str = Field(default="login")


def _digits_only(value: str) -> str:
    return "".join(ch for ch in value if ch.isdigit())


def _normalize_purpose(value: str) -> str:
    purpose = (value or "login").strip().lower()
    if purpose not in {"login", "signup"}:
        raise ValueError("Finalidade inválida.")
    return purpose


def _normalize_phone_br(phone: str) -> str:
    digits = _digits_only(phone)
    if not digits:
        raise ValueError("Telefone inválido.")

    # Assume BR if user typed only local phone.
    if len(digits) in (10, 11):
        digits = f"55{digits}"

    if len(digits) < 12 or len(digits) > 15:
        raise ValueError("Telefone inválido. Use DDI + DDD + número.")

    return f"+{digits}"


def _mask_phone(phone_e164: str) -> str:
    digits = _digits_only(phone_e164)
    if len(digits) < 4:
        return phone_e164
    return f"+{digits[:2]} *****{digits[-4:]}"


def _code_hash(phone_e164: str, code: str) -> str:
    salt = os.getenv("AUTH_OTP_SALT", "")
    if not salt:
        if os.getenv("AUTH_OTP_SALT_STRICT", "0") == "1":
            raise RuntimeError("AUTH_OTP_SALT não configurado.")
        # Backward-compatible fallback to avoid breaking active authentication flows.
        salt = os.getenv("EVOLUTION_API_KEY", "fallback-auth-salt")
    payload = f"{phone_e164}|{code}|{salt}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _request_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    if forwarded:
        return forwarded
    client = request.client.host if request.client else "unknown"
    return client or "unknown"


async def _verify_captcha_if_enabled(token: Optional[str], ip: str) -> None:
    require_captcha = os.getenv("AUTH_OTP_REQUIRE_CAPTCHA", "0") == "1"
    if not require_captcha:
        return

    secret = (os.getenv("AUTH_OTP_CAPTCHA_SECRET") or "").strip()
    if not secret:
        raise HTTPException(status_code=503, detail="Captcha obrigatório não configurado.")
    if not token:
        raise HTTPException(status_code=400, detail="Captcha obrigatório.")

    endpoint = os.getenv(
        "AUTH_OTP_CAPTCHA_VERIFY_URL",
        "https://challenges.cloudflare.com/turnstile/v0/siteverify",
    )
    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            response = await client.post(
                endpoint,
                data={"secret": secret, "response": token, "remoteip": ip},
            )
            response.raise_for_status()
            data = response.json() if "application/json" in response.headers.get("content-type", "") else {}
            if not bool(data.get("success")):
                raise HTTPException(status_code=400, detail="Captcha inválido.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503, detail="Falha ao validar captcha.")


def _otp_message(code: str, ttl_minutes: int) -> str:
    return (
        "PsicoSecretary - validacao de acesso\n\n"
        f"Seu codigo: {code}\n"
        f"Validade: {ttl_minutes} minutos.\n\n"
        "Se voce nao solicitou este codigo, ignore esta mensagem."
    )


def _get_identity_doc_id(phone_e164: str) -> str:
    digest = hashlib.sha256(phone_e164.encode("utf-8")).hexdigest()
    return f"phone_{digest}"


def _as_utc_datetime(value: object) -> Optional[datetime]:
    if not isinstance(value, datetime):
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _deactivate_otp(doc_id: str, reason: str, extra: Optional[dict] = None) -> None:
    now = datetime.now(timezone.utc)
    payload = {
        "active": False,
        "invalidation_reason": reason,
        "invalidated_at": now,
        "updated_at": now,
    }
    if extra:
        payload.update(extra)
    firebase_service.db.collection("auth_phone_otps").document(doc_id).set(payload, merge=True)


def _deactivate_other_otps(phone_e164: str, purpose: str, keep_doc_id: Optional[str] = None) -> None:
    docs = firebase_service.db.collection("auth_phone_otps").where("phone", "==", phone_e164).limit(100).stream()
    for doc in docs:
        if keep_doc_id and doc.id == keep_doc_id:
            continue
        data = doc.to_dict() or {}
        if data.get("purpose") != purpose:
            continue
        if data.get("used") is True:
            continue
        if data.get("active") is False:
            continue
        _deactivate_otp(doc.id, "superseded_by_new_code")


def _find_latest_valid_otp(phone_e164: str, purpose: str) -> Optional[tuple[str, dict]]:
    docs = firebase_service.db.collection("auth_phone_otps").where("phone", "==", phone_e164).limit(50).stream()
    rows: list[tuple[str, dict]] = []
    for doc in docs:
        data = doc.to_dict() or {}
        if data.get("purpose") != purpose:
            continue
        if data.get("used") is True:
            continue
        if data.get("active") is False:
            continue
        rows.append((doc.id, data))

    rows.sort(
        key=lambda row: _as_utc_datetime(row[1].get("created_at")) or datetime(1970, 1, 1, tzinfo=timezone.utc),
        reverse=True,
    )
    now = datetime.now(timezone.utc)
    for doc_id, data in rows:
        expires_at = _as_utc_datetime(data.get("expires_at"))
        if not expires_at:
            _deactivate_otp(doc_id, "invalid_missing_expiration")
            continue
        if expires_at < now:
            _deactivate_otp(doc_id, "expired")
            continue
        return doc_id, data
    return None


@router.post("/whatsapp/request-code")
async def request_whatsapp_code(payload: WhatsAppCodeRequest, request: Request):
    try:
        phone_e164 = _normalize_phone_br(payload.phone)
        purpose = _normalize_purpose(payload.purpose)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    instance_name = os.getenv("AUTH_WHATSAPP_INSTANCE_NAME", "").strip()
    if not instance_name:
        raise HTTPException(
            status_code=503,
            detail="Autenticacao por WhatsApp indisponivel no momento.",
        )

    now = datetime.now(timezone.utc)
    requester_ip = _request_ip(request)
    await _verify_captcha_if_enabled(payload.captcha_token, requester_ip)

    try:
        enforce_rate_limit("otp_ip", requester_ip, int(os.getenv("AUTH_OTP_MAX_REQUESTS_PER_IP_PER_HOUR", "20")), 3600)
        if payload.device_id:
            enforce_rate_limit(
                "otp_device",
                payload.device_id.strip().lower(),
                int(os.getenv("AUTH_OTP_MAX_REQUESTS_PER_DEVICE_PER_HOUR", "20")),
                3600,
            )
    except RateLimitExceeded as exc:
        raise HTTPException(status_code=429, detail=f"Limite de solicitações atingido. Tente em {exc.retry_after_seconds}s.")

    cooldown_seconds = int(os.getenv("AUTH_OTP_COOLDOWN_SECONDS", "60"))
    ttl_minutes = int(os.getenv("AUTH_OTP_TTL_MINUTES", "10"))
    max_requests_hour = int(os.getenv("AUTH_OTP_MAX_REQUESTS_PER_HOUR", "5"))

    # Rate-limits by inspecting recent OTPs for this phone.
    one_hour_ago = now - timedelta(hours=1)
    recent_docs = firebase_service.db.collection("auth_phone_otps").where("phone", "==", phone_e164).limit(100).stream()
    latest_created_at: Optional[datetime] = None
    request_count = 0
    for doc in recent_docs:
        data = doc.to_dict() or {}
        if data.get("purpose") != purpose:
            continue
        created_at = data.get("created_at")
        if not isinstance(created_at, datetime):
            continue
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
            
        if latest_created_at is None or created_at > latest_created_at:
            latest_created_at = created_at
        if created_at >= one_hour_ago:
            request_count += 1

    if latest_created_at:
        elapsed = (now - latest_created_at).total_seconds()
        if elapsed < cooldown_seconds:
            retry_in = int(cooldown_seconds - elapsed)
            raise HTTPException(
                status_code=429,
                detail=f"Aguarde {retry_in}s para solicitar outro codigo.",
            )

    if request_count >= max_requests_hour:
        raise HTTPException(
            status_code=429,
            detail="Limite de codigos por hora atingido. Tente novamente mais tarde.",
        )

    code = f"{secrets.randbelow(900000) + 100000}"
    otp_id = str(uuid.uuid4())
    max_attempts = int(os.getenv("AUTH_OTP_MAX_ATTEMPTS", "5"))
    otp_data = {
        "id": otp_id,
        "phone": phone_e164,
        "purpose": purpose,
        "code_hash": _code_hash(phone_e164, code),
        "attempts": 0,
        "max_attempts": max_attempts,
        "used": False,
        "active": True,
        "expires_at": now + timedelta(minutes=ttl_minutes),
        "created_at": now,
        "updated_at": now,
        "delivery_status": "pending",
    }
    firebase_service.db.collection("auth_phone_otps").document(otp_id).set(otp_data)
    _deactivate_other_otps(phone_e164=phone_e164, purpose=purpose, keep_doc_id=otp_id)

    send_result = await whatsapp_dispatcher.send_text_reliable(
        instance_name=instance_name,
        number=phone_e164,
        text=_otp_message(code, ttl_minutes),
        idempotency_key=f"otp:{otp_id}",
        context_type="auth_otp",
        context_id=otp_id,
        metadata={"purpose": purpose, "ip": requester_ip},
    )
    if not send_result.get("ok") and send_result.get("status") != "retry_scheduled":
        provider_error = extract_provider_error_message(send_result.get("result") or send_result)
        http_status, detail = humanize_whatsapp_error(send_result.get("result") or send_result, operation="request_code")
        firebase_service.db.collection("auth_phone_otps").document(otp_id).set(
            {
                "delivery_status": "failed",
                "active": False,
                "invalidation_reason": "delivery_failed",
                "invalidated_at": datetime.now(timezone.utc),
                "delivery_error": detail,
                "delivery_provider_error": provider_error,
                "delivery_provider_status": send_result.get("status_code"),
                "updated_at": datetime.now(timezone.utc),
            },
            merge=True,
        )
        raise HTTPException(status_code=http_status, detail=detail)

    firebase_service.db.collection("auth_phone_otps").document(otp_id).set(
        {
            "delivery_status": "queued" if send_result.get("status") == "retry_scheduled" else "sent_pending_ack",
            "dispatch_message_id": send_result.get("message_id"),
            "sent_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        },
        merge=True,
    )

    return {
        "message": "Codigo enviado via WhatsApp.",
        "phone": _mask_phone(phone_e164),
        "expires_in_seconds": ttl_minutes * 60,
        "cooldown_seconds": cooldown_seconds,
    }


@router.post("/whatsapp/verify-code")
async def verify_whatsapp_code(payload: WhatsAppCodeVerify):
    try:
        phone_e164 = _normalize_phone_br(payload.phone)
        purpose = _normalize_purpose(payload.purpose)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    code = _digits_only(payload.code)
    if not re.fullmatch(r"\d{6}", code or ""):
        raise HTTPException(status_code=400, detail="Codigo invalido. Use 6 digitos.")

    match = _find_latest_valid_otp(phone_e164, purpose)
    if not match:
        raise HTTPException(status_code=400, detail="Codigo invalido ou expirado.")

    otp_id, otp_data = match
    max_attempts = int(otp_data.get("max_attempts", 5))
    attempts = int(otp_data.get("attempts", 0))
    now = datetime.now(timezone.utc)
    expires_at = _as_utc_datetime(otp_data.get("expires_at"))
    if not expires_at or expires_at < now:
        _deactivate_otp(otp_id, "expired")
        raise HTTPException(status_code=400, detail="Codigo invalido ou expirado.")

    if attempts >= max_attempts:
        _deactivate_otp(otp_id, "max_attempts_reached")
        raise HTTPException(
            status_code=429,
            detail="Numero maximo de tentativas atingido. Solicite um novo codigo.",
        )

    expected_hash = str(otp_data.get("code_hash", ""))
    provided_hash = _code_hash(phone_e164, code)
    if not hmac.compare_digest(expected_hash, provided_hash):
        attempts += 1
        reached_limit = attempts >= max_attempts
        payload = {"attempts": attempts, "updated_at": datetime.now(timezone.utc)}
        if reached_limit:
            payload.update(
                {
                    "active": False,
                    "invalidation_reason": "max_attempts_reached",
                    "invalidated_at": datetime.now(timezone.utc),
                }
            )
        firebase_service.db.collection("auth_phone_otps").document(otp_id).set(payload, merge=True)
        remaining = max(0, max_attempts - attempts)
        raise HTTPException(
            status_code=400,
            detail=f"Codigo incorreto. Tentativas restantes: {remaining}.",
        )

    firebase_service.db.collection("auth_phone_otps").document(otp_id).set(
        {
            "used": True,
            "active": False,
            "invalidation_reason": "verified",
            "invalidated_at": now,
            "used_at": now,
            "updated_at": now,
        },
        merge=True,
    )

    identity_doc_id = _get_identity_doc_id(phone_e164)
    identity_ref = firebase_service.db.collection("auth_phone_identities").document(identity_doc_id)
    identity_snapshot = identity_ref.get()
    identity_data = identity_snapshot.to_dict() if identity_snapshot.exists else None

    is_new_user = not bool(identity_data)
    if identity_data and identity_data.get("uid"):
        uid = str(identity_data["uid"])
    else:
        uid = f"wa_{uuid.uuid4().hex[:24]}"
        try:
            firebase_auth.create_user(uid=uid, phone_number=phone_e164)
        except Exception:
            # Fallback if phone is already used by another auth account/provider.
            firebase_auth.create_user(uid=uid)

        identity_ref.set(
            {
                "id": identity_doc_id,
                "uid": uid,
                "phone": phone_e164,
                "created_at": now,
                "updated_at": now,
                "verified_at": now,
                "provider": "whatsapp_otp",
            }
        )

    identity_ref.set(
        {
            "last_login_at": now,
            "updated_at": now,
            "verified_at": now,
            "provider": "whatsapp_otp",
        },
        merge=True,
    )

    custom_token = firebase_auth.create_custom_token(uid).decode("utf-8")
    return {
        "custom_token": custom_token,
        "uid": uid,
        "is_new_user": is_new_user,
        "phone": _mask_phone(phone_e164),
        "phone_e164": phone_e164,
    }
