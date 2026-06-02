from datetime import datetime, timedelta, timezone
import asyncio
import hashlib
import hmac
import logging
import os
import re
import secrets
import uuid
from typing import Optional

import httpx
import jwt as pyjwt
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.services.supabase import get_supabase_client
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


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    phone: str = Field(..., min_length=8, max_length=25)
    name: str = Field(..., min_length=2, max_length=200)
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)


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
    salt = os.getenv("AUTH_OTP_SALT")
    if not salt:
        raise RuntimeError(
            "AUTH_OTP_SALT must be configured for OTP code hashing. "
            "Set AUTH_OTP_SALT to a unique, secret string."
        )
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
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    if isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                return dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except (ValueError, TypeError):
            return None
    return None


def _create_supabase_token(uid: str, phone: str, email: str = "") -> str:
    """Generate a Supabase-compatible JWT for the given user.

    Includes all standard Supabase Auth claims (sub, email, phone,
    app_metadata, user_metadata, aal, amr) so the Supabase JS SDK
    can construct a valid User object from the token alone.

    SECURITY NOTE: This function generates custom JWTs directly using
    SUPABASE_JWT_SECRET, bypassing Supabase Auth's built-in token management
    (refresh tokens, token revocation, session management). This means:
    - There is no way to revoke sessions generated this way.
    - Tokens have a fixed 24-hour TTL and cannot be refreshed.
    - If SUPABASE_JWT_SECRET is compromised, all tokens are compromised.
    For production, prefer supabase.auth.admin.generate_link() or Supabase
    Auth API for token generation with proper session management.
    """
    jwt_secret = os.environ.get("SUPABASE_JWT_SECRET", "")
    if not jwt_secret:
        raise RuntimeError("SUPABASE_JWT_SECRET not configured for token generation.")
    now = int(datetime.now(timezone.utc).timestamp())
    payload = {
        "sub": uid,
        "aud": "authenticated",
        "role": "authenticated",
        "email": email,
        "phone": phone,
        "iat": now,
        "exp": now + 86400,
        "app_metadata": {"provider": "phone", "providers": ["phone"]},
        "user_metadata": {},
        "aal": "aal1",
        "amr": [{"method": "otp", "timestamp": now}],
    }
    return pyjwt.encode(payload, jwt_secret, algorithm="HS256")


def _deactivate_otp(doc_id: str, reason: str, extra: Optional[dict] = None) -> None:
    now = datetime.now(timezone.utc)
    payload = {
        "id": doc_id,
        "active": False,
        "invalidation_reason": reason,
        "invalidated_at": now.isoformat(),
        "updated_at": now.isoformat(),
    }
    if extra:
        payload.update(extra)
    supabase = get_supabase_client()
    supabase.table("auth_phone_otps").update(payload).eq("id", doc_id).execute()


def _deactivate_other_otps(phone_e164: str, purpose: str, keep_doc_id: Optional[str] = None) -> None:
    supabase = get_supabase_client()
    result = supabase.table("auth_phone_otps").select("id, purpose, used, active").eq("phone", phone_e164).limit(100).execute()
    for row in (result.data or []):
        row_id = row.get("id")
        if keep_doc_id and row_id == keep_doc_id:
            continue
        if row.get("purpose") != purpose:
            continue
        if row.get("used") is True:
            continue
        if row.get("active") is False:
            continue
        _deactivate_otp(row_id, "superseded_by_new_code")


def _find_latest_valid_otp(phone_e164: str, purpose: str) -> Optional[tuple[str, dict]]:
    supabase = get_supabase_client()
    result = supabase.table("auth_phone_otps").select("*").eq("phone", phone_e164).limit(50).execute()
    rows: list[tuple[str, dict]] = []
    for row in (result.data or []):
        row_id = row.pop("id", None)
        if row.get("purpose") != purpose:
            continue
        if row.get("used") is True:
            continue
        if row.get("active") is False:
            continue
        rows.append((row_id, row))

    rows.sort(
        key=lambda r: _as_utc_datetime(r[1].get("created_at")) or datetime(1970, 1, 1, tzinfo=timezone.utc),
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
    import traceback
    logger = logging.getLogger("ogni")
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
    try:
        supabase = get_supabase_client()
        recent_result = supabase.table("auth_phone_otps").select("purpose, created_at").eq("phone", phone_e164).limit(100).execute()
    except Exception as exc:
        logger.error("Failed to query auth_phone_otps: %s", exc)
        raise HTTPException(status_code=503, detail="Servico temporariamente indisponivel.")

    latest_created_at: Optional[datetime] = None
    request_count = 0
    for row in (recent_result.data or []):
        if row.get("purpose") != purpose:
            continue
        created_at = row.get("created_at")
        if isinstance(created_at, str):
            try:
                created_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            except Exception:
                continue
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
        "expires_at": (now + timedelta(minutes=ttl_minutes)).isoformat(),
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
        "delivery_status": "pending",
    }
    try:
        supabase.table("auth_phone_otps").upsert(otp_data, on_conflict="id").execute()
        _deactivate_other_otps(phone_e164=phone_e164, purpose=purpose, keep_doc_id=otp_id)
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to insert auth_phone_otps: %s", exc)
        raise HTTPException(status_code=503, detail="Servico temporariamente indisponivel.")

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
        try:
            supabase.table("auth_phone_otps").update({
                "delivery_status": "failed",
                "active": False,
                "invalidation_reason": "delivery_failed",
                "delivery_error": detail,
                "delivery_provider_error": provider_error,
                "delivery_provider_status": send_result.get("status_code"),
            }).eq("id", otp_id).execute()
        except Exception:
            pass
        raise HTTPException(status_code=http_status, detail=detail)

    try:
        supabase.table("auth_phone_otps").update({
            "delivery_status": "queued" if send_result.get("status") == "retry_scheduled" else "sent_pending_ack",
            "dispatch_message_id": send_result.get("message_id"),
            "sent_at": datetime.now(timezone.utc).isoformat(),
        }).eq("id", otp_id).execute()
    except Exception as exc:
        logger.error("Failed to update auth_phone_otps delivery status: %s", exc)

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
        supabase = get_supabase_client()
        update_data = {"attempts": attempts, "updated_at": datetime.now(timezone.utc).isoformat()}
        if reached_limit:
            update_data.update({
                "active": False,
                "invalidation_reason": "max_attempts_reached",
            })
        supabase.table("auth_phone_otps").update(update_data).eq("id", otp_id).execute()
        remaining = max(0, max_attempts - attempts)
        raise HTTPException(
            status_code=400,
            detail=f"Codigo incorreto. Tentativas restantes: {remaining}.",
        )

    supabase = get_supabase_client()
    supabase.table("auth_phone_otps").update({
        "used": True,
        "active": False,
        "invalidation_reason": "verified",
        "used_at": now.isoformat(),
    }).eq("id", otp_id).execute()

    logger = logging.getLogger("ogni")

    # Look up phone identity — must have been created by /auth/register first
    identity_doc_id = _get_identity_doc_id(phone_e164)
    identity_result = supabase.table("auth_phone_identities").select("*").eq("identity_id", identity_doc_id).execute()
    identity_data = identity_result.data[0] if identity_result.data else None

    if identity_data and identity_data.get("uid"):
        # Existing identity — login with the linked UID (may be same UID as email)
        uid = str(identity_data["uid"])
        is_new_user = False
    elif os.getenv("AUTH_LEGACY_WHATSAPP_SIGNUP") == "1":
        # Legacy fallback: create user + identity on verify-code (old behavior)
        try:
            user_resp = await asyncio.to_thread(
                supabase.auth.admin.create_user,
                {"phone": phone_e164, "phone_confirm": True, "user_metadata": {"provider": "whatsapp_otp"}},
            )
            uid = user_resp.user.id
            is_new_user = True
        except Exception as create_exc:
            logger.error("create_user failed for phone %s: %s", _mask_phone(phone_e164), create_exc)
            try:
                rpc_resp = supabase.rpc("find_user_by_phone", {"phone_number": phone_e164}).execute()
                uid = rpc_resp.data[0]["user_id"] if rpc_resp.data else None
            except Exception as rpc_exc:
                logger.error("find_user_by_phone RPC failed: %s", rpc_exc)
                uid = None
            if not uid:
                logger.warning("Could not resolve UUID for phone %s", _mask_phone(phone_e164))
                uid = str(uuid.uuid4())
            is_new_user = True

        supabase.table("auth_phone_identities").insert({
            "identity_id": identity_doc_id,
            "uid": uid,
            "phone": phone_e164,
            "provider": "whatsapp_otp",
            "verified_at": now.isoformat(),
        }).execute()
    elif purpose == "signup":
        raise HTTPException(
            status_code=400,
            detail="Faça cadastro primeiro com email e telefone.",
        )
    else:
        raise HTTPException(
            status_code=404,
            detail="Telefone nao cadastrado. Cadastre-se primeiro com email e telefone.",
        )

    supabase.table("auth_phone_identities").update({
        "last_login_at": now.isoformat(),
        "verified_at": now.isoformat(),
        "provider": "whatsapp_otp",
    }).eq("uid", uid).execute()

    # Look up email for the JWT (unified auth: single UID has both email and phone)
    user_email = ""
    try:
        user_resp = await asyncio.to_thread(supabase.auth.admin.get_user_by_id, uid)
        if user_resp and user_resp.user and user_resp.user.email:
            user_email = user_resp.user.email
    except Exception:
        pass

    access_token = _create_supabase_token(uid, phone_e164, email=user_email)
    return {
        "access_token": access_token,
        "uid": uid,
        "is_new_user": is_new_user,
        "phone": _mask_phone(phone_e164),
        "phone_e164": phone_e164,
    }


@router.post("/register")
async def register_user(payload: RegisterRequest):
    """Unified registration: email (required) + phone (required) + name.

    Creates a single Supabase Auth user with both email and phone linked
    to the same UID. Password is optional — if omitted, login is only via
    WhatsApp OTP.
    """
    logger = logging.getLogger("ogni")
    email = payload.email.strip().lower()
    phone_e164 = _normalize_phone_br(payload.phone)
    name = payload.name.strip()

    # Validate email format
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(status_code=400, detail="Email invalido.")

    supabase = get_supabase_client()

    # Check email availability
    try:
        existing = await asyncio.to_thread(supabase.auth.admin.list_users)
        for u in existing:
            if u.email and u.email.lower() == email:
                raise HTTPException(status_code=409, detail="Email ja cadastrado.")
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("list_users failed during register: %s", exc)
        raise HTTPException(status_code=503, detail="Servico temporariamente indisponivel.")

    # Check phone availability
    identity_doc_id = _get_identity_doc_id(phone_e164)
    try:
        phone_check = supabase.table("auth_phone_identities") \
            .select("uid") \
            .eq("identity_id", identity_doc_id) \
            .maybe_single() \
            .execute()
        if phone_check.data:
            raise HTTPException(status_code=409, detail="Telefone ja cadastrado.")
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("phone identity check failed during register: %s", exc)
        raise HTTPException(status_code=503, detail="Servico temporariamente indisponivel.")

    # Create user in Supabase Auth
    password = payload.password or secrets.token_urlsafe(32)
    try:
        user_resp = await asyncio.to_thread(
            supabase.auth.admin.create_user,
            {
                "email": email,
                "password": password,
                "email_confirm": True,
                "user_metadata": {"name": name, "phone": phone_e164},
                "app_metadata": {"role": "psychologist", "provider": "email", "providers": ["email"]},
            },
        )
        uid = user_resp.user.id
    except Exception as exc:
        err_msg = str(exc).lower()
        if "already" in err_msg or "registered" in err_msg or "exists" in err_msg:
            raise HTTPException(status_code=409, detail="Email ja cadastrado.")
        logger.error("create_user failed during register: %s", exc)
        raise HTTPException(status_code=503, detail="Erro ao criar usuario.")

    # Create phone identity linked to same UID
    now = datetime.now(timezone.utc)
    try:
        supabase.table("auth_phone_identities").insert({
            "identity_id": identity_doc_id,
            "uid": uid,
            "phone": phone_e164,
            "provider": "whatsapp_otp",
            "verified_at": now.isoformat(),
            "last_login_at": now.isoformat(),
        }).execute()
    except Exception as exc:
        logger.error("phone identity insert failed for uid=%s: %s", uid, exc)
        # Non-fatal: user exists, can link phone later

    has_password = bool(payload.password)
    response = {
        "uid": uid,
        "email": email,
        "phone": _mask_phone(phone_e164),
        "methods": ["email", "whatsapp"] if has_password else ["whatsapp"],
    }

    if not has_password:
        response["next_step"] = "verify_otp"
    else:
        # Generate access token for immediate login
        access_token = _create_supabase_token(uid, phone_e164, email=email)
        response["access_token"] = access_token

    return response


@router.get("/check-availability")
async def check_availability(email: str = "", phone: str = ""):
    """Check if email and/or phone are available for registration.

    Returns {email: {available: bool}, phone: {available: bool}}.
    Missing query params are omitted from the response.
    """
    result = {}
    supabase = get_supabase_client()

    if email:
        email_clean = email.strip().lower()
        try:
            users = await asyncio.to_thread(supabase.auth.admin.list_users)
            email_taken = any(
                u.email and u.email.lower() == email_clean for u in users
            )
        except Exception:
            email_taken = False
        result["email"] = {"available": not email_taken}

    if phone:
        try:
            phone_e164 = _normalize_phone_br(phone)
            identity_doc_id = _get_identity_doc_id(phone_e164)
            phone_check = supabase.table("auth_phone_identities") \
                .select("uid") \
                .eq("identity_id", identity_doc_id) \
                .maybe_single() \
                .execute()
            result["phone"] = {"available": not bool(phone_check.data)}
        except ValueError:
            result["phone"] = {"available": False}

    return result
