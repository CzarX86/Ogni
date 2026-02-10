from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, List
from app.services.firebase import firebase_service
from app.services.auth import get_psychologist_id, is_owner
from app.models.schemas import Psychologist

router = APIRouter(prefix="/psychologists", tags=["psychologists"])

@router.get("/permissions")
async def get_permissions(is_system_owner: bool = Depends(is_owner)):
    """
    Returns security permissions for the current user.
    """
    return {
        "is_owner": is_system_owner,
        "roles": ["owner"] if is_system_owner else ["psychologist"]
    }

@router.get("/me", response_model=Psychologist)
async def get_me(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Retrieves the full profile for the authenticated psychologist.
    """
    psychologist = firebase_service.get("psychologists", psychologist_id, Psychologist)
    if not psychologist:
        # Create a default psychologist profile if not exists
        default_profile = Psychologist(
            id=psychologist_id, 
            settings={
                "ai_model": "gpt-4o-mini",
                "working_hours": {"start": "08:00", "end": "18:00"},
                "availability": {}
            }
        )
        firebase_service.update("psychologists", psychologist_id, default_profile.dict())
        return default_profile
    return psychologist

@router.get("/settings")
async def get_settings(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Retrieves the settings for the authenticated psychologist.
    """
    psychologist = firebase_service.get("psychologists", psychologist_id, Psychologist)
    if not psychologist or not psychologist.settings:
        return {"ai_model": "gpt-4o-mini"}
    
    return psychologist.settings

@router.post("/settings")
async def update_settings(settings: Dict, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Updates the settings for the authenticated psychologist.
    """
    psychologist = firebase_service.get("psychologists", psychologist_id, Psychologist)
    existing_settings = psychologist.settings if psychologist else {}
    new_settings = {**existing_settings, **settings}
    firebase_service.update("psychologists", psychologist_id, {"settings": new_settings})
    return {"message": "Settings updated successfully"}

@router.post("/profile")
async def update_profile(profile_data: Dict, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Updates the top-level profile fields and/or settings.
    """
    # This will merge the provided fields into the psychologist document
    firebase_service.update("psychologists", psychologist_id, profile_data)
    return {"message": "Profile updated successfully"}
