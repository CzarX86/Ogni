"""Finance API Package

Finance domain modules for managing financial operations.
"""

from .records import router as finance_records_router
from .recurring import router as finance_recurring_router
from .accountant import router as finance_accountant_router
from .mock import router as finance_mock_router

router = finance_records_router

__all__ = [
    "router",
    "finance_records_router",
    "finance_recurring_router",
    "finance_accountant_router",
    "finance_mock_router",
]
