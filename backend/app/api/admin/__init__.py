"""Admin API Package

Admin domain modules for managing system-wide operations.
13 sub-routers: 9 existing (Phase 2) + 4 new (Phase 4, Plan 06).
"""

from .subscriptions import router as admin_subscriptions_router
from .accountants import router as admin_accountants_router
from .prompts import router as admin_prompts_router
from .onboarding import router as admin_onboarding_router
from .billing import router as admin_billing_router
from .features import router as admin_features_router
from .ai_pricing import router as admin_ai_pricing_router
from .branding import router as admin_branding_router
from .agentos import router as admin_agentos_router
from .overview import router as admin_overview_router
from .psychologists_support import router as admin_psychologists_support_router
from .approvals import router as admin_approvals_router
from .ai_tool_calls import router as admin_ai_tool_calls_router

__all__ = [
    "admin_subscriptions_router",
    "admin_accountants_router",
    "admin_prompts_router",
    "admin_onboarding_router",
    "admin_billing_router",
    "admin_features_router",
    "admin_ai_pricing_router",
    "admin_branding_router",
    "admin_agentos_router",
    "admin_overview_router",
    "admin_psychologists_support_router",
    "admin_approvals_router",
    "admin_ai_tool_calls_router",
]

# ============================================================================
# Re-export monolithic admin.py router for backward compatibility
# admin.py (app/api/admin.py) is the original monolithic file. When the
# admin/ package is imported, the admin.py module is shadowed by the package.
# This re-export ensures `from app.api.admin import router as admin_router`
# still works, giving access to remaining routes (whatsapp/auth-instance).
# ============================================================================

import importlib.util
import sys
from pathlib import Path

_LEGACY_PATH = Path(__file__).resolve().parent.parent / 'admin.py'
if _LEGACY_PATH.exists():
    # FIXME(FRAGILE): Dynamic import via importlib is fragile.
    # Relative imports in admin.py (e.g. `from .admin._shared import ...`)
    # depend on __package__ being set correctly by the spec loader.
    # Any change to the module layout or import mechanism can silently
    # break these routes. Move the remaining admin.py routes (WhatsApp
    # auth-instance management) into a dedicated sub-module under
    # app/api/admin/ and remove this dynamic import entirely.
    _spec = importlib.util.spec_from_file_location(
        'app.api.admin_legacy',
        str(_LEGACY_PATH),
    )
    _legacy = importlib.util.module_from_spec(_spec)
    # Use a namespace key that doesn't collide with app.api.admin (the package)
    sys.modules['app.api.admin_legacy'] = _legacy
    _spec.loader.exec_module(_legacy)
    router = _legacy.router
    # Expose the router so `from app.api.admin import router` resolves it
    # from this __init__.py (the package's namespace)
