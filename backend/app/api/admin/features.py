"""Admin Feature Grants Management Module"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner
from app.services.firebase import firebase_service
from app.services.feature_access import FEATURE_GRANTS_COLLECTION, resolve_feature_access
from ._shared import _ensure_owner, _to_iso_deep, _coerce_datetime

router = APIRouter(prefix="/admin/feature-grants", tags=["admin-features"])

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
    db = firebase_service.db
    query = db.collection(FEATURE_GRANTS_COLLECTION)
    if tenant_id:
        query = query.where("tenant_id", "==", tenant_id)
    grants = [{"id": doc.id, **doc.to_dict()} for doc in query.get()]
    return {"grants": _to_iso_deep(grants)}

@router.post("")
async def create_grant(payload: FeatureGrantCreatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    db = firebase_service.db
    data = payload.dict()
    data["granted_at"] = datetime.now(timezone.utc)
    if payload.expires_at:
        data["expires_at"] = _coerce_datetime(payload.expires_at)
    doc_ref = db.collection(FEATURE_GRANTS_COLLECTION).document()
    doc_ref.set(data)
    return {"id": doc_ref.id, **data}

@router.put("/{grant_id}")
async def update_grant(grant_id: str, payload: FeatureGrantUpdatePayload, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    db = firebase_service.db
    doc_ref = db.collection(FEATURE_GRANTS_COLLECTION).document(grant_id)
    if not doc_ref.get().exists:
        raise HTTPException(status_code=404, detail="Grant not found")
    update_data = {k: v for k, v in payload.dict(exclude_unset=True).items() if v is not None}
    if update_data.get("expires_at"):
        update_data["expires_at"] = _coerce_datetime(update_data["expires_at"])
    doc_ref.update(update_data)
    return {"message": "Grant updated", "id": grant_id}

@router.delete("/{grant_id}")
async def delete_grant(grant_id: str, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    db = firebase_service.db
    doc_ref = db.collection(FEATURE_GRANTS_COLLECTION).document(grant_id)
    if not doc_ref.get().exists:
        raise HTTPException(status_code=404, detail="Grant not found")
    doc_ref.delete()
    return {"message": "Grant deleted", "id": grant_id}

@router.get("/resolve")
async def resolve_access(tenant_id: str, feature: str, user=Depends(get_current_user), owner: bool = Depends(is_owner)):
    _ensure_owner(owner)
    access = resolve_feature_access(tenant_id, feature)
    return {"tenant_id": tenant_id, "feature": feature, "granted": access}
