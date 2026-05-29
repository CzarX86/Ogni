from fastapi import Security, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

import os
import logging
from typing import List, Optional

# Security: List of owner emails that can access "God Mode"
# Configure via OWNER_EMAILS_CSV env var (comma-separated) or fall back to defaults.
# These emails are matched against the email claim in the Supabase JWT.
# IMPORTANT: Keep this list minimal. Owners have unrestricted access to all tenant data.
_DEFAULT_OWNER_EMAILS = ["julio.cezar777@gmail.com", "admin@psicosecretary.com"]
_owner_csv = os.getenv("OWNER_EMAILS_CSV", "").strip()
if _owner_csv:
    OWNER_EMAILS = [e.strip().lower() for e in _owner_csv.split(",") if e.strip()]
else:
    OWNER_EMAILS = list(_DEFAULT_OWNER_EMAILS)

security = HTTPBearer(auto_error=False)

# SECURITY HARDENING: Production environment detection
# MOCK_AUTH and emulator bypasses are NEVER allowed in production
_PRODUCTION_ENV_VALUES = ("production", "prod")

def _is_production_environment() -> bool:
    """
    Returns True if running in a production environment.
    This check is used to disable development bypasses in production.
    """
    env = os.getenv("ENV", "").lower()
    return env in _PRODUCTION_ENV_VALUES

async def get_current_user(res: HTTPAuthorizationCredentials = Security(security)):
    """
    Verifies the Firebase ID token and returns the decoded token.
    The 'uid' in the token corresponds to the Psychologist.id (tenant_id).
    Bypasses token verification ONLY in local development (emulator mode).
    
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
        bool(os.getenv("FIRESTORE_EMULATOR_HOST") or os.getenv("MOCK_AUTH"))
        and not is_prod
    )

    if is_dev_bypass_enabled:
        # Local development bypass — email is deliberately non-owner
        if not res:
            return {"uid": "local-dev-user", "email": "dev@localhost.local"}

        # If there's a token, try to decode it, but don't fail if it's "dummy"
        token = res.credentials
        if token == "local-dev-token" or token == "undefined" or token == "null":
            return {"uid": "local-dev-user", "email": "dev@localhost.local"}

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
        if not jwt_secret:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="JWT secret not configured",
            )
        decoded_token = pyjwt.decode(
            token,
            jwt_secret,
            algorithms=["HS256"],
            audience="authenticated",
            options={"require": ["sub", "exp", "aud"]},
        )
        require_verified_email = os.getenv("REQUIRE_VERIFIED_EMAIL", "1") != "0"
        if require_verified_email and decoded_token.get("email") and not decoded_token.get("email_verified", False):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Email not verified. Please verify your email before continuing.",
            )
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
            return {"uid": "local-dev-user", "email": "dev@localhost.local"}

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
    """
    email = user.get("email", "").lower()
    return email in [e.lower() for e in OWNER_EMAILS]


def _normalized_owner_emails() -> List[str]:
    return [email.lower() for email in OWNER_EMAILS]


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
    Returns normalized role list using custom claims + owner fallback.

    Supported custom claims:
    - role: "accountant"
    - roles: ["accountant", ...]
    """
    is_user_owner = owner
    if is_user_owner is None:
        is_user_owner = user.get("email", "").lower() in _normalized_owner_emails()

    roles = _normalize_roles(user.get("roles"))
    roles += _normalize_roles(user.get("role"))

    if is_user_owner and "owner" not in roles:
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

    owner = email in _normalized_owner_emails()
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
    owner = email in _normalized_owner_emails()
    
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
