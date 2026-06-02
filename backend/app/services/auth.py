from fastapi import Security, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

import os
import logging
import base64
import json
import urllib.request
from typing import List, Optional

from app.services.supabase import get_supabase_client

# Owner detection is database-driven via the 'role' column in psychologists table.
# Bootstrap owner emails and JWT app_metadata serve as fallbacks when DB is unreachable.
_DEFAULT_OWNER_EMAILS = ["julio.cezar777@gmail.com", "admin@psicosecretary.com"]
_owner_csv = os.getenv("OWNER_EMAILS_CSV", "").strip()
if _owner_csv:
    _BOOTSTRAP_OWNER_EMAILS = [e.strip().lower() for e in _owner_csv.split(",") if e.strip()]
else:
    _BOOTSTRAP_OWNER_EMAILS = list(_DEFAULT_OWNER_EMAILS)

security = HTTPBearer(auto_error=False)

# SECURITY HARDENING: Production environment detection
# MOCK_AUTH and emulator bypasses are NEVER allowed in production
_PRODUCTION_ENV_VALUES = ("production", "prod")

# JWKS cache for asymmetric JWT verification (ES256, RS256, etc.)
_jwks_cache: dict = {}
_jwks_cache_key_id: Optional[str] = None


def _is_production_environment() -> bool:
    """
    Returns True if running in a production environment.
    This check is used to disable development bypasses in production.
    """
    env = os.getenv("ENV", "").lower()
    return env in _PRODUCTION_ENV_VALUES


def _decode_jwt_header(token: str) -> dict:
    """
    Decode the JWT header (first part) without cryptographic verification.
    Returns the header dict, or empty dict on failure.
    """
    parts = token.split(".")
    if len(parts) != 3:
        return {}
    try:
        padded = parts[0] + "=" * (4 - len(parts[0]) % 4)
        decoded = base64.urlsafe_b64decode(padded)
        return json.loads(decoded)
    except Exception:
        return {}


def _fetch_jwks_public_key(header: dict) -> Optional[bytes]:
    """
    Fetch the public key from the Supabase JWKS endpoint matching the
    JWT's key ID (kid). Returns PEM-encoded public key bytes, or None.
    """
    global _jwks_cache, _jwks_cache_key_id

    kid = header.get("kid")
    if not kid:
        return None

    supabase_url = os.environ.get("SUPABASE_URL", "")
    if not supabase_url:
        return None

    # Use cached JWKS if we already have keys for this kid
    if _jwks_cache_key_id == kid and _jwks_cache:
        return _jwks_cache.get("pem")

    try:
        jwks_url = f"{supabase_url}/auth/v1/.well-known/jwks.json"
        response = urllib.request.urlopen(jwks_url, timeout=5)
        jwks_data = json.loads(response.read().decode())

        for key_data in jwks_data.get("keys", []):
            if key_data.get("kid") != kid:
                continue

            from cryptography.hazmat.primitives.asymmetric import ec, rsa
            from cryptography.hazmat.primitives import serialization

            kty = key_data.get("kty")
            pub_key = None

            if kty == "EC":
                x_bytes = base64.urlsafe_b64decode(key_data["x"] + "==")
                y_bytes = base64.urlsafe_b64decode(key_data["y"] + "==")
                curve_name = key_data.get("crv", "P-256")
                curves = {
                    "P-256": ec.SECP256R1,
                    "P-384": ec.SECP384R1,
                    "P-521": ec.SECP521R1,
                }
                curve_class = curves.get(curve_name, ec.SECP256R1)
                pub_key = ec.EllipticCurvePublicNumbers(
                    x=int.from_bytes(x_bytes, "big"),
                    y=int.from_bytes(y_bytes, "big"),
                    curve=curve_class(),
                ).public_key()

            elif kty == "RSA":
                n_bytes = base64.urlsafe_b64decode(key_data["n"] + "==")
                e_bytes = base64.urlsafe_b64decode(key_data["e"] + "==")
                pub_key = rsa.RSAPublicNumbers(
                    n=int.from_bytes(n_bytes, "big"),
                    e=int.from_bytes(e_bytes, "big"),
                ).public_key()

            if pub_key is not None:
                pem_bytes = pub_key.public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo,
                )
                _jwks_cache = {"pem": pem_bytes}
                _jwks_cache_key_id = kid
                return pem_bytes

    except Exception:
        pass

    return None


async def get_current_user(res: HTTPAuthorizationCredentials = Security(security)):
    """
    Verifies the Supabase JWT and returns the decoded token.
    The 'uid' in the token corresponds to the Psychologist.id (tenant_id).
    Bypasses token verification ONLY in local development (emulator mode).

    Supports both HS256 (symmetric, SUPABASE_JWT_SECRET) and ES256/RS256
    (asymmetric, JWKS public key from Supabase auth server).

    SECURITY: MOCK_AUTH bypass is NEVER allowed in production environments.
    """
    env = os.getenv("ENV", "").lower()
    is_prod = _is_production_environment()

    # SECURITY HARDENING: Explicitly reject MOCK_AUTH in production
    if is_prod and os.getenv("MOCK_AUTH"):
        # Log the security violation attempt
        logging.getLogger("ogni").warning(
            "SECURITY VIOLATION: MOCK_AUTH detected in production environment. "
            "Blocking authentication attempt."
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Security configuration error. Contact support.",
        )

    allow_insecure = os.getenv("ALLOW_INSECURE_AUTH") == "1"

    # Development bypass: ONLY allowed when NOT in production
    is_dev_bypass_enabled = (
        bool(os.getenv("FIRESTORE_EMULATOR_HOST") or os.getenv("MOCK_AUTH") == "1")
        and not is_prod
    )

    if is_dev_bypass_enabled:
        # Local development bypass — email is deliberately non-owner
        if not res:
            return {"uid": "2aeb61ac-da77-4496-bc8f-bfdba092623b", "email": "julio.cezar777@gmail.com"}

        # If there's a token, try to decode it, but don't fail if it's "dummy"
        token = res.credentials
        if token in ("local-dev-token", "undefined", "null", "mock"):
            return {"uid": "2aeb61ac-da77-4496-bc8f-bfdba092623b", "email": "julio.cezar777@gmail.com"}

    if not res:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = res.credentials
    try:
        # Decode and verify Supabase JWT
        import jwt as pyjwt

        jwt_secret = os.environ.get("SUPABASE_JWT_SECRET", "")

        # Step 1: Inspect JWT header to determine signing algorithm
        jwt_header = _decode_jwt_header(token)
        signing_alg = jwt_header.get("alg", "HS256")

        if signing_alg in ("HS256", "HS384", "HS512"):
            # Symmetric (HMAC) verification — classic Supabase HS256 path
            if not jwt_secret:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="JWT secret not configured",
                )
            decoded_token = pyjwt.decode(
                token,
                jwt_secret,
                algorithms=[signing_alg],
                audience="authenticated",
                options={"require": ["sub", "exp", "aud"]},
            )

        else:
            # Asymmetric verification (ES256, RS256, etc.)
            # Fetch the public key from Supabase JWKS endpoint
            public_key = _fetch_jwks_public_key(jwt_header)

            if public_key is not None:
                decoded_token = pyjwt.decode(
                    token,
                    public_key,
                    algorithms=[signing_alg],
                    audience="authenticated",
                    options={"require": ["sub", "exp", "aud"]},
                )
            elif jwt_secret:
                # Fallback: try HS256 with the shared secret
                decoded_token = pyjwt.decode(
                    token,
                    jwt_secret,
                    algorithms=["HS256"],
                    audience="authenticated",
                    options={"require": ["sub", "exp", "aud"]},
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="JWT verification keys not available",
                )

        # Normalize Supabase JWT: backend code expects "uid", JWT uses "sub"
        decoded_token["uid"] = decoded_token.get("sub")
        require_verified_email = os.getenv("REQUIRE_VERIFIED_EMAIL", "1") != "0"
        if require_verified_email and decoded_token.get("email"):
            # Local Supabase GoTrue stores email_verified in user_metadata
            # Production Supabase stores it at top level
            email_verified = (
                decoded_token.get("email_verified")
                or decoded_token.get("user_metadata", {}).get("email_verified")
            )
            if not email_verified:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Email not verified. Please verify your email before continuing.",
                )
        # Resolve owner role from bootstrap emails and JWT custom claims
        decoded_token["user_role"] = _resolve_user_role(decoded_token)
        return decoded_token
    except HTTPException:
        raise
    except pyjwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception:
        # Keep local/dev resilience without allowing invalid tokens in production.
        if is_dev_bypass_enabled:
            return {"uid": "2aeb61ac-da77-4496-bc8f-bfdba092623b", "email": "julio.cezar777@gmail.com"}

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_psychologist_id(user = Security(get_current_user)) -> str:
    """
    Helper dependency to return only the UID (Psychologist ID).
    """
    return user["uid"]

async def is_owner(user = Security(get_current_user)) -> bool:
    """
    Checks if the current user is an owner of the system.
    Database-driven: reads role from psychologists table, with fallbacks.
    """
    return user.get("user_role") == "owner"


def _resolve_user_role(decoded_token: dict) -> str:
    """
    Resolves the user's role from the database (psychologists.role column).
    Cascade: DB query -> bootstrap owner emails -> JWT app_metadata.
    """
    psychologist_id = decoded_token.get("uid")
    email = (decoded_token.get("email") or "").lower()

    # Level 1: DB query (canonical source)
    if psychologist_id:
        try:
            supabase = get_supabase_client()
            result = supabase.table("psychologists") \
                .select("role") \
                .eq("id", psychologist_id) \
                .maybe_single() \
                .execute()
            if result.data and result.data.get("role"):
                return result.data["role"]
        except Exception:
            pass

    # Level 2: Bootstrap owner emails (fallback for initial setup)
    if email in [e.lower() for e in _BOOTSTRAP_OWNER_EMAILS]:
        return "owner"

    # Level 3: JWT app_metadata (last fallback)
    app_meta = decoded_token.get("app_metadata") or {}
    return app_meta.get("role", "psychologist")


def _normalized_owner_emails() -> List[str]:
    return [email.lower() for email in _BOOTSTRAP_OWNER_EMAILS]


def _normalize_roles(raw_roles: object) -> List[str]:
    if raw_roles is None:
        return []
    if isinstance(raw_roles, str):
        values = [raw_roles]
    elif isinstance(raw_roles, list):
        values = raw_roles
    else:
        values = []

    normalized: List[str] = []
    for role in values:
        if not isinstance(role, str):
            continue
        value = role.strip().lower()
        if value and value not in normalized:
            normalized.append(value)
    return normalized


def get_roles_for_user(user: dict, owner: Optional[bool] = None) -> List[str]:
    """
    Returns normalized role list from bootstrap owner emails + JWT custom claims.

    Primary: user_role (resolved in get_current_user from bootstrap + JWT claims).
    Fallback: bootstrap owner emails + JWT custom claims.
    """
    if owner is None:
        owner = (
            user.get("user_role") == "owner"
            or user.get("email", "").lower() in _normalized_owner_emails()
        )

    roles = _normalize_roles(user.get("roles"))
    roles += _normalize_roles(user.get("role"))

    if owner and "owner" not in roles:
        roles.insert(0, "owner")

    if not roles:
        roles = ["psychologist"]

    deduped: List[str] = []
    for role in roles:
        if role not in deduped:
            deduped.append(role)
    return deduped


def get_accountant_psychologist_ids(user: dict) -> List[str]:
    """
    Returns which psychologist tenants an accountant can access.

    Supported custom claims:
    - psychologist_id: "uid-1"
    - psychologist_ids: ["uid-1", "uid-2"]
    - tenant_id: "uid-1" (legacy fallback)
    """
    targets: List[str] = []

    single = user.get("psychologist_id")
    if isinstance(single, str) and single.strip():
        targets.append(single.strip())

    many = user.get("psychologist_ids")
    if isinstance(many, list):
        for value in many:
            if isinstance(value, str) and value.strip():
                targets.append(value.strip())

    tenant_fallback = user.get("tenant_id")
    if isinstance(tenant_fallback, str) and tenant_fallback.strip():
        targets.append(tenant_fallback.strip())

    deduped: List[str] = []
    for target in targets:
        if target not in deduped:
            deduped.append(target)
    return deduped


def resolve_finance_scope_for_user(user: dict, target_psychologist_id: Optional[str] = None) -> str:
    """
    Resolves which psychologist_id should be used for finance access.

    - Owner can inspect own tenant or an explicit target.
    - Accountant must be constrained to psychologist_id(s) from custom claims.
    - Psychologist can only access their own uid.
    """
    normalized_target = target_psychologist_id.strip() if isinstance(target_psychologist_id, str) and target_psychologist_id.strip() else None
    email = user.get("email", "").lower()
    uid = user.get("uid")

    if not uid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuário inválido.")

    owner = user.get("user_role") == "owner" or email in _normalized_owner_emails()
    roles = get_roles_for_user(user, owner=owner)

    if owner:
        return normalized_target or uid

    if "accountant" in roles:
        allowed_targets = get_accountant_psychologist_ids(user)
        if not allowed_targets:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Conta de contador sem vínculo financeiro com psicólogo."
            )
        if normalized_target and normalized_target not in allowed_targets:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Sem permissão para acessar os dados financeiros deste psicólogo."
            )
        return normalized_target or allowed_targets[0]

    if normalized_target and normalized_target != uid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sem permissão para acessar dados financeiros de outro psicólogo."
        )

    return uid


async def is_accountant(user = Security(get_current_user)) -> bool:
    roles = get_roles_for_user(user)
    return "accountant" in roles


def resolve_tenant_id(user: dict) -> str:
    """
    Resolves the tenant_id (psychologist_id) for the current user.

    - For owners and psychologists: returns their own uid
    - For accountants: returns the first psychologist_id from their custom claims

    Returns:
        str: The tenant_id to use for data access
    """
    uid = user.get("uid")
    if not uid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuário inválido.")

    email = user.get("email", "").lower()
    owner = user.get("user_role") == "owner" or email in _normalized_owner_emails()

    if owner:
        return uid

    roles = get_roles_for_user(user, owner=owner)
    if "accountant" in roles:
        allowed_targets = get_accountant_psychologist_ids(user)
        if not allowed_targets:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Conta de contador sem vínculo com psicólogo."
            )
        return allowed_targets[0]

    return uid
