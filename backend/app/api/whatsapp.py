from fastapi import APIRouter, HTTPException, Depends
from app.services.whatsapp_service import whatsapp_service
from app.services.auth import get_current_user
from app.services.whatsapp_qr import normalize_qr_payload
from app.services.whatsapp_errors import humanize_whatsapp_error
from typing import Dict, Any

router = APIRouter(prefix="/whatsapp", tags=["whatsapp"])

def _is_not_found(result: Dict[str, Any]) -> bool:
    return result.get("status_code") == 404

def _is_already_exists(result: Dict[str, Any]) -> bool:
    message = str(result.get("error", "")).lower()
    return "already" in message and "exist" in message or result.get("status_code") == 409

@router.get("/status")
async def get_status(user = Depends(get_current_user)):
    """Checks the connection status of the user's WhatsApp instance."""
    instance_name = f"tenant_{user['uid']}"
    result = await whatsapp_service.get_instance_status(instance_name)
    if "error" in result:
        if _is_not_found(result):
            return {"instance": {"instanceName": instance_name, "state": "closed"}, "exists": False}
        status_code, detail = humanize_whatsapp_error(result, operation="status")
        raise HTTPException(status_code=status_code, detail=detail)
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
            return normalize_qr_payload(qr_result)
        status_code, detail = humanize_whatsapp_error(status, operation="status")
        raise HTTPException(status_code=status_code, detail=detail)
    instance_state = status.get("instance", {}).get("state")
    
    if instance_state == "open":
        return {"status": "connected", "message": "WhatsApp is already connected."}
        
    # Get QR code
    qr_result = await whatsapp_service.get_qr_code(instance_name)
    if "error" in qr_result:
        if create_failed:
            status_code, detail = humanize_whatsapp_error(create_result, operation="connect")
            raise HTTPException(status_code=status_code, detail=detail)
        status_code, detail = humanize_whatsapp_error(qr_result, operation="connect")
        raise HTTPException(status_code=status_code, detail=detail)
    return normalize_qr_payload(qr_result)

@router.post("/disconnect")
async def disconnect(user = Depends(get_current_user)):
    """Logs out from the WhatsApp instance."""
    instance_name = f"tenant_{user['uid']}"
    result = await whatsapp_service.logout_instance(instance_name)
    if "error" in result:
        if _is_not_found(result):
            return {"message": "Instance not found; treated as disconnected."}
        status_code, detail = humanize_whatsapp_error(result, operation="disconnect")
        raise HTTPException(status_code=status_code, detail=detail)
    return {"message": "WhatsApp disconnected."}
