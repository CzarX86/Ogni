from fastapi import APIRouter, HTTPException, Depends
from app.services.firebase import firebase_service
from app.services.auth import get_psychologist_id
from app.models.schemas import Psychologist
from typing import Dict

router = APIRouter(prefix="/psychologists", tags=["psychologists"])

@router.get("/settings", response_model=Dict)
async def get_settings(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Retrieves the settings for the authenticated psychologist.
    """
    psychologist = firebase_service.get("psychologists", psychologist_id, Psychologist)
    if not psychologist:
        # Create a default psychologist profile if not exists
        return {"ai_model": "gpt-4o-mini"}
    
    return psychologist.settings or {"ai_model": "gpt-4o-mini"}

@router.post("/settings")
async def update_settings(settings: Dict, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Updates the settings for the authenticated psychologist.
    """
    # Fetch existing to merge settings dictionary if it exists
    psychologist = firebase_service.get("psychologists", psychologist_id, Psychologist)
    existing_settings = psychologist.settings if psychologist else {}
    
    new_settings = {**existing_settings, **settings}
    
    # This now uses set(merge=True) internally, creating the doc if it doesn't exist
    firebase_service.update("psychologists", psychologist_id, {"settings": new_settings})
    
    return {"message": "Settings updated successfully"}
