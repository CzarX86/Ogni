"""Admin API Package

Admin domain modules for managing system-wide operations.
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
]
