"""Admin Subscriptions Management Module

Endpoints for managing psychologist subscriptions.
Routes for overview, psychologists support were migrated to
overview.py and psychologists_support.py respectively.
"""
from fastapi import APIRouter
from app.services.auth import is_owner
from ._shared import _ensure_owner

router = APIRouter(prefix="/admin", tags=["admin-subscriptions"])

# Subscription-specific routes (if any) will be added here.
# Routes previously here were moved to:
#   - overview.py:  /admin/overview, /admin/ai/insights, /admin/finance/dashboard
#   - psychologists_support.py:  /admin/psychologists, /admin/psychologists/*/support/*
