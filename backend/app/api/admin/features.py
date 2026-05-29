"""Admin Feature Grants Management Module"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner
from app.services.supabase import get_supabase_client
from app.services.feature_access import FEATURE_GRANTS_COLLECTION, resolve_feature_access
from ._shared import _ensure_owner, _to_iso_deep, _coerce_datetime

router = APIRouter(prefix="/admin/feature-grants", tags=["admin-features"])

FEATURE_GRANTS_TABLE = "feature_grants"

class FeatureGrantCreatePayload(BaseModel):
    tenant_id: str
    feature: str
    granted: bool = True
    expires_at: Optional[str] = None
    notes: Optional[str] = None

class FeatureGrantUpdatePayload(BaseModel):
    granted: Optional[bool] = None
    expires_at: Optional[str] = None
    notes: Optional[str] = None

@router.get("")
async def list_grants(tenant_id: Optional[str] = None, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    query = supabase.table(FEATURE_GRANTS_TABLE).select("*")
    if tenant_id:
        query = query.eq("psychologist_id", tenant_id)
    result = query.execute()
    grants = result.data or []
    return {"grants": _to_iso_deep(grants)}

@router.post("")
async def create_grant(payload: FeatureGrantCreatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    data = {
        "psychologist_id": payload.tenant_id,
        "feature_key": payload.feature,
        "enabled": payload.granted,
    }
    if payload.notes:
        data["limits"] = {"notes": payload.notes}
    result = supabase.table(FEATURE_GRANTS_TABLE).insert(data).execute()
    created = result.data[0] if result.data else data
    return {"id": created.get("id"), **created}

@router.put("/{grant_id}")
async def update_grant(grant_id: str, payload: FeatureGrantUpdatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    existing = supabase.table(FEATURE_GRANTS_TABLE).select("id").eq("id", grant_id).execute()
    if not existing.data:
        raise HTTPException(status_code=404, detail="Grant not found")

    update_data = {}
    if payload.granted is not None:
        update_data["enabled"] = payload.granted
    if payload.notes is not None:
        update_data["limits"] = {"notes": payload.notes}

    if update_data:
        supabase.table(FEATURE_GRANTS_TABLE).update(update_data).eq("id", grant_id).execute()

    return {"message": "Grant updated", "id": grant_id}

@router.delete("/{grant_id}")
async def delete_grant(grant_id: str, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    supabase = get_supabase_client()
    existing = supabase.table(FEATURE_GRANTS_TABLE).select("id").eq("id", grant_id).execute()
    if not existing.data:
        raise HTTPException(status_code=404, detail="Grant not found")
    supabase.table(FEATURE_GRANTS_TABLE).delete().eq("id", grant_id).execute()
    return {"message": "Grant deleted", "id": grant_id}

@router.get("/resolve")
async def resolve_access(tenant_id: str, feature: str, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    access = resolve_feature_access(tenant_id, feature)
    return {"tenant_id": tenant_id, "feature": feature, "granted": access}
