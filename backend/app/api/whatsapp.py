

from fastapi import APIRouter, HTTPException, Depends
from app.services.whatsapp_service import whatsapp_service
from app.services.auth import get_current_user
from app.services.whatsapp_qr import normalize_qr_payload
from app.services.whatsapp_errors import humanize_whatsapp_error
from app.services.firebase import firebase_service
from typing import Dict, Any
from datetime import datetime, timezone
import logging
"""WhatsApp instance management endpoints.

Expose tenant-scoped endpoints to inspect, connect and disconnect a WhatsApp
instance used by the application. The handlers translate provider errors
using ``humanize_whatsapp_error`` and persist a small state snapshot under
the psychologist's settings for UI consumption.
"""

router = APIRouter(prefix="/whatsapp", tags=["whatsapp"])
logger = logging.getLogger("psicosecretary")

def _is_not_found(result: Dict[str, Any]) -> bool:
    """Return True when the provider result represents a 404 / not found.

    The provider may return an ``error`` dict and/or ``status_code``; this
    helper centralizes the not-found detection logic for the module.
    """
    return result.get("status_code") == 404

def _is_already_exists(result: Dict[str, Any]) -> bool:
    """
    Check if the error in the result indicates that a resource already exists.
    
    Determines if the given result contains an "already exists" error by checking
    the error message or HTTP status code.
    
    Args:
        result: A dictionary containing the response result, which may include
                "error" and "status_code" keys.
    
    Returns:
        bool: True if the result indicates a resource already exists (based on
              error message containing both "already" and "exist", or status code
              409). False otherwise.
    """
    message = str(result.get("error", "")).lower()
    return "already" in message and "exist" in message or result.get("status_code") == 409

def _persist_whatsapp_snapshot(
    user: Dict[str, Any],
    *,
    state: str,
    exists: bool,
    extra: Dict[str, Any] | None = None,
) -> None:
    """Persist a small snapshot of the WhatsApp instance state into Firestore.

    The snapshot is stored under the psychologist document in
    ``settings.whatsapp`` and contains the instance name, state, existence
    boolean and a last updated timestamp. Any extra information can be
    provided via ``extra`` and will be merged into the snapshot.

    Args:
        user: Authenticated user dict (expects a ``uid`` key).
        state: Logical state string (e.g., 'connecting', 'open', 'closed').
        exists: Whether the instance exists in the provider.
        extra: Optional dict with additional fields to persist.
    """
    uid = str(user.get("uid") or "").strip()
    if not uid:
        return

    snapshot: Dict[str, Any] = {
        "instance_name": f"tenant_{uid}",
        "state": str(state or "unknown"),
        "exists": bool(exists),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    if isinstance(extra, dict):
        snapshot.update(extra)

    try:
        firebase_service.update(
            "psychologists",
            uid,
            {"settings": {"whatsapp": snapshot}},
            user_id=uid,
        )
    except Exception:
        logger.exception("Failed to persist whatsapp snapshot to Firestore for uid=%s", uid)

@router.get("/status")
async def get_status(user = Depends(get_current_user)):
    """Checks the connection status of the user's WhatsApp instance."""
    instance_name = f"tenant_{user['uid']}"
    result = await whatsapp_service.get_instance_status(instance_name)
    if "error" in result:
        if _is_not_found(result):
            _persist_whatsapp_snapshot(user, state="closed", exists=False)
            return {"instance": {"instanceName": instance_name, "state": "closed"}, "exists": False}
        status_code, detail = humanize_whatsapp_error(result, operation="status")
        raise HTTPException(status_code=status_code, detail=detail)
    state = str((result.get("instance") or {}).get("state") or "unknown")
    _persist_whatsapp_snapshot(user, state=state, exists=True)
    return result

@router.post("/connect")
async def connect(user = Depends(get_current_user)):
    """Creates an instance and returns the connection QR code."""
    instance_name = f"tenant_{user['uid']}"
    
    # Try to create instance first
    create_result = await whatsapp_service.create_instance(instance_name)
    create_failed = "error" in create_result and not _is_already_exists(create_result)
    
    # Then get connection status/QR
    status = await whatsapp_service.get_instance_status(instance_name)
    if "error" in status:
        if _is_not_found(status):
            # Instance may still be initializing; try to fetch QR directly
            qr_result = await whatsapp_service.get_qr_code(instance_name)
            if "error" in qr_result:
                if create_failed:
                    status_code, detail = humanize_whatsapp_error(create_result, operation="connect")
                    raise HTTPException(status_code=status_code, detail=detail)
                status_code, detail = humanize_whatsapp_error(qr_result, operation="connect")
                raise HTTPException(status_code=status_code, detail=detail)
            _persist_whatsapp_snapshot(
                user,
                state="connecting",
                exists=True,
                extra={"last_qr_requested_at": datetime.now(timezone.utc).isoformat()},
            )
            return normalize_qr_payload(qr_result)
        status_code, detail = humanize_whatsapp_error(status, operation="status")
        raise HTTPException(status_code=status_code, detail=detail)
    instance_state = status.get("instance", {}).get("state")
    
    if instance_state == "open":
        _persist_whatsapp_snapshot(
            user,
            state="open",
            exists=True,
            extra={"connected_at": datetime.now(timezone.utc).isoformat()},
        )
        return {"status": "connected", "message": "WhatsApp is already connected."}
        
    # Get QR code
    qr_result = await whatsapp_service.get_qr_code(instance_name)
    if "error" in qr_result:
        if create_failed:
            status_code, detail = humanize_whatsapp_error(create_result, operation="connect")
            raise HTTPException(status_code=status_code, detail=detail)
        status_code, detail = humanize_whatsapp_error(qr_result, operation="connect")
        raise HTTPException(status_code=status_code, detail=detail)
    _persist_whatsapp_snapshot(
        user,
        state="connecting",
        exists=True,
        extra={"last_qr_requested_at": datetime.now(timezone.utc).isoformat()},
    )
    return normalize_qr_payload(qr_result)

@router.post("/disconnect")
async def disconnect(user = Depends(get_current_user)):
    """Logs out from the WhatsApp instance."""
    instance_name = f"tenant_{user['uid']}"
    result = await whatsapp_service.logout_instance(instance_name)
    if "error" in result:
        if _is_not_found(result):
            _persist_whatsapp_snapshot(
                user,
                state="closed",
                exists=False,
                extra={"disconnected_at": datetime.now(timezone.utc).isoformat()},
            )
            return {"message": "Instance not found; treated as disconnected."}
        status_code, detail = humanize_whatsapp_error(result, operation="disconnect")
        raise HTTPException(status_code=status_code, detail=detail)
    _persist_whatsapp_snapshot(
        user,
        state="closed",
        exists=False,
        extra={"disconnected_at": datetime.now(timezone.utc).isoformat()},
    )
    return {"message": "WhatsApp disconnected."}
