"""Chat API Package

Chat domain modules for AI assistant interactions.
"""

from .main import router as chat_main_router
from .onboarding import router as chat_onboarding_router

router = chat_main_router

__all__ = [
    "router",
    "chat_main_router",
    "chat_onboarding_router",
]
