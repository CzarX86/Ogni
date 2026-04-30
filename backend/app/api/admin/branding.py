"""Admin Branding/Orb Configuration Module"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any
from pydantic import BaseModel, Field

from app.services.auth import get_current_user, is_owner
from app.services.orb_branding import load_orb_branding_config, save_orb_branding_config
from ._shared import _ensure_owner

router = APIRouter(prefix="/admin", tags=["admin-branding"])

class OrbBrandingConfig(BaseModel):
    orb_style: str = "liquid"
    orb_position: str = "navbar"
    orb_color_primary: str = "#6366f1"
    orb_color_secondary: str = "#8b5cf6"
    orb_size: str = "medium"
    orb_animation: str = "float"
    custom_logo_url: str = ""
    custom_brand_name: str = ""

@router.get("/orb-config")
async def get_orb_config(user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    """Get orb branding configuration."""
    _ensure_owner(owner)
    config = load_orb_branding_config()
    return {"config": config}

@router.post("/orb-config")
async def save_orb_config(payload: OrbBrandingConfig, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    """Save orb branding configuration."""
    _ensure_owner(owner)
    save_orb_branding_config(payload.dict())
    return {"message": "Configuration saved", "config": payload.dict()}
