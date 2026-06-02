"""
Monolithic admin.py — reduced to unique routes without sub-router equivalents.

Remaining routes:
  - /admin/whatsapp/auth-instance/status
  - /admin/whatsapp/auth-instance/connect
  - /admin/whatsapp/auth-instance/disconnect

All other /admin/* routes have been extracted to app/api/admin/ sub-routers.
"""
from datetime import datetime, timedelta, timezone
import os
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, HTTPException

from app.services.auth import get_current_user, is_owner
from app.services.supabase import get_supabase_client
from app.services.whatsapp_errors import humanize_whatsapp_error
from app.services.whatsapp_qr import normalize_qr_payload
from app.services.whatsapp_service import whatsapp_service
from app.config.env_registry import get_env_status
from .admin._shared import _ensure_owner

router = APIRouter(prefix="/admin", tags=["admin"])


# ============================================================================
# Helpers
# ============================================================================


def _auth_whatsapp_instance_name() -> str:
    return os.getenv("AUTH_WHATSAPP_INSTANCE_NAME", "").strip()


def _is_not_found(result: Dict[str, Any]) -> bool:
    return result.get("status_code") == 404


def _is_already_exists(result: Dict[str, Any]) -> bool:
    message = str(result.get("error", "")).lower()
    return ("already" in message and "exist" in message) or result.get("status_code") == 409


# ============================================================================
# WhatsApp Auth Instance Routes
# ============================================================================


@router.get("/whatsapp/auth-instance/status")
async def get_auth_whatsapp_status(owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    instance_name = _auth_whatsapp_instance_name()
    if not instance_name:
        return {
            "configured": False,
            "connected": False,
            "state": "not_configured",
            "instance_name": None,
            "exists": False,
        }

    result = await whatsapp_service.get_instance_status(instance_name)
    if "error" in result:
        if _is_not_found(result):
            return {
                "configured": True,
                "connected": False,
                "state": "closed",
                "instance_name": instance_name,
                "exists": False,
            }
        status_code, detail = humanize_whatsapp_error(result, operation="status")
        raise HTTPException(status_code=status_code, detail=detail)

    state = result.get("instance", {}).get("state", "unknown")
    return {
        "configured": True,
        "connected": state == "open",
        "state": state,
        "instance_name": instance_name,
        "exists": True,
    }


@router.post("/whatsapp/auth-instance/connect")
async def connect_auth_whatsapp(
    owner: bool = Depends(is_owner),
    phone_number: Optional[str] = Body(None, embed=True),
):
    _ensure_owner(owner)
    instance_name = _auth_whatsapp_instance_name()
    if not instance_name:
        raise HTTPException(
            status_code=400,
            detail="AUTH_WHATSAPP_INSTANCE_NAME nao configurado no backend.",
        )

    create_result = await whatsapp_service.create_instance(instance_name)
    create_failed = "error" in create_result and not _is_already_exists(create_result)

    status = await whatsapp_service.get_instance_status(instance_name)
    if "error" in status and not _is_not_found(status):
        status_code, detail = humanize_whatsapp_error(status, operation="status")
        raise HTTPException(status_code=status_code, detail=detail)

    if "error" not in status and status.get("instance", {}).get("state") == "open":
        return {
            "configured": True,
            "connected": True,
            "state": "open",
            "instance_name": instance_name,
            "message": "WhatsApp de autenticacao ja esta conectado.",
        }

    qr_result = await whatsapp_service.get_qr_code(instance_name, phone_number=phone_number)
    if "error" in qr_result:
        if create_failed:
            status_code, detail = humanize_whatsapp_error(create_result, operation="connect")
            raise HTTPException(status_code=status_code, detail=detail)
        status_code, detail = humanize_whatsapp_error(qr_result, operation="connect")
        raise HTTPException(status_code=status_code, detail=detail)

    return {
        "configured": True,
        "connected": False,
        "state": "pending",
        "instance_name": instance_name,
        **normalize_qr_payload(qr_result),
    }


@router.post("/whatsapp/auth-instance/disconnect")
async def disconnect_auth_whatsapp(owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    instance_name = _auth_whatsapp_instance_name()
    if not instance_name:
        raise HTTPException(
            status_code=400,
            detail="AUTH_WHATSAPP_INSTANCE_NAME nao configurado no backend.",
        )

    result = await whatsapp_service.logout_instance(instance_name)
    if "error" in result and not _is_not_found(result):
        status_code, detail = humanize_whatsapp_error(result, operation="disconnect")
        raise HTTPException(status_code=status_code, detail=detail)

    return {
        "configured": True,
        "connected": False,
        "state": "closed",
        "instance_name": instance_name,
        "message": "WhatsApp de autenticacao desconectado.",
    }


# ============================================================================
# WhatsApp Webhook Events (Live Feed)
# ============================================================================


@router.get("/whatsapp/webhook-events")
async def get_webhook_events(
    limit: int = 50,
    direction: Optional[str] = None,
    before: Optional[str] = None,
    owner: bool = Depends(is_owner),
):
    """Owner-only live feed of WhatsApp webhook events from chat_messages."""
    _ensure_owner(owner)
    supabase = get_supabase_client()

    query = (
        supabase.table("chat_messages")
        .select("*")
        .order("created_at", desc=True)
        .limit(min(limit, 200))
    )

    if direction and direction in ("inbound", "outbound"):
        query = query.eq("direction", direction)

    if before:
        query = query.lt("created_at", before)

    result = query.execute()

    return {
        "events": result.data or [],
        "count": len(result.data) if result.data else 0,
    }


@router.get("/env-registry")
async def get_env_registry(user: dict = Depends(get_current_user)):
    """Retorna metadados de todas as variaveis de ambiente esperadas.

    NUNCA expoe valores — apenas se estao setadas ou nao.
    Apenas owner pode acessar.
    """
    _ensure_owner(user)
    return get_env_status()
