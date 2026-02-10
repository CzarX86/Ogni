from fastapi import APIRouter, HTTPException, Depends
from app.services.whatsapp_service import whatsapp_service
from app.services.auth import get_current_user
from typing import Dict, Any

router = APIRouter(prefix="/whatsapp", tags=["whatsapp"])

@router.get("/status")
async def get_status(user = Depends(get_current_user)):
    """Checks the connection status of the user's WhatsApp instance."""
    instance_name = f"tenant_{user['uid']}"
    result = await whatsapp_service.get_instance_status(instance_name)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@router.post("/connect")
async def connect(user = Depends(get_current_user)):
    """Creates an instance and returns the connection QR code."""
    instance_name = f"tenant_{user['uid']}"
    
    # Try to create instance first
    create_result = await whatsapp_service.create_instance(instance_name)
    
    # Then get connection status/QR
    status = await whatsapp_service.get_instance_status(instance_name)
    instance_state = status.get("instance", {}).get("state")
    
    if instance_state == "open":
        return {"status": "connected", "message": "WhatsApp is already connected."}
        
    # Get QR code
    qr_result = await whatsapp_service.get_qr_code(instance_name)
    if "error" in qr_result:
        raise HTTPException(status_code=500, detail=qr_result["error"])
    return qr_result

@router.post("/disconnect")
async def disconnect(user = Depends(get_current_user)):
    """Logs out from the WhatsApp instance."""
    instance_name = f"tenant_{user['uid']}"
    # In Evolution API, disconnect/logout is usually done via instance management
    # For now, we can implement a simple logout if the API supports it or just delete/recreate
    # Evolution API v2 uses /instance/logout/{instance}
    # We can add this to the service later if needed.
    return {"message": "Disconnect feature coming soon."}
