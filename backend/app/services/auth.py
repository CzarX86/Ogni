from fastapi import Security, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth
from app.services.firebase import firebase_service # Initialized firebase_admin

import os

security = HTTPBearer(auto_error=False)

async def get_current_user(res: HTTPAuthorizationCredentials = Security(security)):
    """
    Verifies the Firebase ID token and returns the decoded token.
    The 'uid' in the token corresponds to the Psychologist.id (tenant_id).
    Bypasses token verification if running in emulator mode.
    """
    if os.getenv("FIRESTORE_EMULATOR_HOST"):
        # Local development bypass
        if not res:
            return {"uid": "local-dev-user", "email": "dev@example.com"}
        
        # If there's a token, try to decode it, but don't fail if it's "dummy"
        token = res.credentials
        if token == "local-dev-token" or token == "undefined" or token == "null":
            return {"uid": "local-dev-user", "email": "dev@example.com"}
            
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
        # Final fallback for emulator if verification fails
        if os.getenv("FIRESTORE_EMULATOR_HOST"):
            return {"uid": "local-dev-user", "email": "dev@example.com"}
            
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
