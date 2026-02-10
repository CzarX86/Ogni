from fastapi import Security, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth
from app.services.firebase import firebase_service # Initialized firebase_admin

import os

# Security: List of owner emails that can access "God Mode"
OWNER_EMAILS = ["julio.cezar777@gmail.com", "admin@psicosecretary.com"]

security = HTTPBearer(auto_error=False)

async def get_current_user(res: HTTPAuthorizationCredentials = Security(security)):
    """
    Verifies the Firebase ID token and returns the decoded token.
    The 'uid' in the token corresponds to the Psychologist.id (tenant_id).
    Bypasses token verification if running in emulator mode.
    """
    if os.getenv("FIRESTORE_EMULATOR_HOST") or os.getenv("MOCK_AUTH"):
        # Local development bypass
        if not res:
            return {"uid": "local-dev-user", "email": "julio.cezar777@gmail.com"}
        
        # If there's a token, try to decode it, but don't fail if it's "dummy"
        token = res.credentials
        if token == "local-dev-token" or token == "undefined" or token == "null":
            return {"uid": "local-dev-user", "email": "julio.cezar777@gmail.com"}
            
    if not res:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = res.credentials
    try:
        decoded_token = auth.verify_id_token(token)
        return decoded_token
    except Exception as e:
        # Final fallback for emulator or mock auth if verification fails
        if os.getenv("FIRESTORE_EMULATOR_HOST") or os.getenv("MOCK_AUTH"):
            return {"uid": "local-dev-user", "email": "julio.cezar777@gmail.com"}
            
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication credentials: {str(e)}",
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
