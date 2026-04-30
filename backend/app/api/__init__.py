"""API Routes Package"""

from .chat import router as chat_router
from .patients import router as patient_router
from .appointments import router as appointment_router
from .psychologists import router as psychologist_router
from .finance import router as finance_router
from .ai import router as ai_router
from .admin import router as admin_router
from .auth_public import router as auth_public_router
from .accountants_public import router as accountants_public_router
from .invitations import router as invitations_router
from .whatsapp import router as whatsapp_router
from .feedback import router as feedback_router
from .clinical_ai import router as clinical_ai_router
from .usage import router as usage_router

__all__ = ["chat_router", "patient_router", "appointment_router", "psychologist_router", "finance_router", "ai_router", "admin_router", "auth_public_router", "accountants_public_router", "invitations_router", "whatsapp_router", "feedback_router", "clinical_ai_router", "usage_router"]
