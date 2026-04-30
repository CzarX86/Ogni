"""AgentOS Service Module

Complete AgentOS integration with authentication and monitoring.
"""
import os
import jwt
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Depends, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

try:
    from agno.os import AgentOS
except Exception:
    AgentOS = None


class AgentOSConfig:
    """AgentOS Configuration."""
    def __init__(self) -> None:
        self.base_url = os.getenv("AGENTOS_BASE_URL", "").strip() or None
        self.api_url = os.getenv("AGENTOS_API_URL", "").strip() or None
        self.token_secret = os.getenv("AGENTOS_TOKEN_SECRET", "dev-secret").strip()
        self.enable = bool(self.base_url or self.api_url)
        self.token_expiry_hours = int(os.getenv("AGENTOS_TOKEN_EXPIRY_HOURS", "24"))


class AgentOSTokenManager:
    """Manage AgentOS authentication tokens."""
    
    def __init__(self, secret: str, expiry_hours: int = 24):
        self.secret = secret
        self.expiry_hours = expiry_hours
    
    def create_token(self, user_id: str, tenant_id: str) -> str:
        """Create JWT token for AgentOS access."""
        payload = {
            "user_id": user_id,
            "tenant_id": tenant_id,
            "exp": datetime.now(timezone.utc) + timedelta(hours=self.expiry_hours),
            "iat": datetime.now(timezone.utc),
            "type": "agentos",
        }
        return jwt.encode(payload, self.secret, algorithm="HS256")
    
    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify and decode JWT token."""
        try:
            payload = jwt.decode(token, self.secret, algorithms=["HS256"])
            if payload.get("type") != "agentos":
                raise HTTPException(status_code=403, detail="Invalid token type")
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid token")


# Global instances
_token_manager = None


def get_token_manager() -> AgentOSTokenManager:
    """Get or create token manager."""
    global _token_manager
    if _token_manager is None:
        config = AgentOSConfig()
        _token_manager = AgentOSTokenManager(config.token_secret, config.token_expiry_hours)
    return _token_manager


security = HTTPBearer(auto_error=False)


async def require_agentos_token(
    credentials: HTTPAuthorizationCredentials = Security(security),
) -> Dict[str, Any]:
    """Require valid AgentOS token."""
    if not credentials:
        raise HTTPException(status_code=401, detail="Missing authentication token")
    
    token_manager = get_token_manager()
    return token_manager.verify_token(credentials.credentials)


def attach_agentos(app: FastAPI) -> None:
    """Attach AgentOS to FastAPI application."""
    config = AgentOSConfig()
    
    if not config.enable:
        return
    
    if AgentOS is None:
        app.logger.warning("AgentOS not available - library not installed") if hasattr(app, "logger") else None
        return
    
    try:
        agent_os = AgentOS(base_app=app)
        app.mount("/agentos", agent_os.get_app())
        if hasattr(app, "logger"):
            app.logger.info("AgentOS mounted at /agentos")
    except Exception as e:
        if hasattr(app, "logger"):
            app.logger.error(f"Failed to mount AgentOS: {e}")


def create_agentos_router() -> any:
    """Create AgentOS API router with authentication."""
    from fastapi import APIRouter
    
    router = APIRouter(prefix="/agentos", tags=["agentos"])
    
    @router.post("/token")
    async def get_agentos_token(user=Depends(require_agentos_token)):
        """Get AgentOS access token."""
        token_manager = get_token_manager()
        token = token_manager.create_token(
            user_id=user.get("user_id"),
            tenant_id=user.get("tenant_id"),
        )
        return {
            "token": token,
            "expires_in": config.token_expiry_hours * 3600,
            "token_type": "Bearer",
        }
    
    @router.get("/status")
    async def get_agentos_status(user=Depends(require_agentos_token)):
        """Get AgentOS status."""
        return {
            "status": "active",
            "user_id": user.get("user_id"),
            "tenant_id": user.get("tenant_id"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    
    return router
