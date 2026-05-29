"""Admin Subscriptions Management Module

Endpoints for managing psychologist subscriptions.
Routes for overview, psychologists support were migrated to
overview.py and psychologists_support.py respectively.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner
from app.services.firebase import firebase_service
from app.services.billing_catalog import get_billing_catalog, resolve_plan_pricing
from app.services.feature_access import FEATURE_GRANTS_COLLECTION
from ._shared import (
    _ensure_owner,
    _to_iso_deep,
    _coerce_datetime,
    _coerce_float,
)

router = APIRouter(prefix="/admin", tags=["admin-subscriptions"])

# Subscription-specific routes (if any) will be added here.
# Routes previously here were moved to:
#   - overview.py:  /admin/overview, /admin/ai/insights, /admin/finance/dashboard
#   - psychologists_support.py:  /admin/psychologists, /admin/psychologists/*/support/*
