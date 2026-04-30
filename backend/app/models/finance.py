"""Finance Models Module"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime, timezone
from .base import BaseIDModel


class FinancialRecordType:
    """Financial record type constants."""
    REVENUE = "receita"
    EXPENSE = "despesa"


class RecurringExpenseType:
    """Recurring expense type constants."""
    FIXED = "fixo"
    PERCENTAGE = "percentual"


class RecurringExpensePercentageBase:
    """Recurring expense percentage base constants."""
    REVENUE = "receita"
    GROSS_PROFIT = "lucro_bruto"
    NET_PROFIT = "lucro_liquido"


class RecurringExpenseRecurrence:
    """Recurring expense recurrence constants."""
    WEEKLY = "semanal"
    BIWEEKLY = "quinzenal"
    MONTHLY = "mensal"
    BIMONTHLY = "bimestral"
    YEARLY = "anual"


class RecurringValuePoint(BaseModel):
    """Recurring expense value point."""
    value: float
    valid_from: datetime


class FinancialRecord(BaseIDModel):
    """Financial record model."""
    psychologist_id: str
    type: str = "receita"
    amount: float
    description: str
    category: Optional[str] = None
    patient_id: Optional[str] = None
    appointment_id: Optional[str] = None
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    payment_method: Optional[str] = None
    payment_status: str = "pending"
    paid_at: Optional[datetime] = None
    notes: Optional[str] = None
    created_by: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    custom_fields: Dict[str, str] = Field(default_factory=dict)


class FinancialRecordCreate(BaseModel):
    """Create financial record DTO."""
    type: str = "receita"
    amount: float
    description: str
    category: Optional[str] = None
    patient_id: Optional[str] = None
    appointment_id: Optional[str] = None
    date: Optional[datetime] = None
    payment_method: Optional[str] = None
    notes: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


class RecurringExpense(BaseIDModel):
    """Recurring expense model."""
    psychologist_id: str
    type: str = "fixo"
    description: str
    category: Optional[str] = None
    amount: Optional[float] = None
    percentage_base: Optional[str] = None
    value_history: List[RecurringValuePoint] = Field(default_factory=list)
    recurrence: str = "mensal"
    active: bool = True
    start_date: datetime
    end_date: Optional[datetime] = None
    payment_day: Optional[int] = None
    notes: Optional[str] = None
    created_by: Optional[str] = None


class RecurringExpenseCreate(BaseModel):
    """Create recurring expense DTO."""
    type: str = "fixo"
    description: str
    category: Optional[str] = None
    amount: Optional[float] = None
    percentage_base: Optional[str] = None
    recurrence: str = "mensal"
    start_date: datetime
    end_date: Optional[datetime] = None
    payment_day: Optional[int] = None
    notes: Optional[str] = None


class RecurringExpenseUpdate(BaseModel):
    """Update recurring expense DTO."""
    description: Optional[str] = None
    category: Optional[str] = None
    amount: Optional[float] = None
    percentage_base: Optional[str] = None
    recurrence: Optional[str] = None
    end_date: Optional[datetime] = None
    payment_day: Optional[int] = None
    notes: Optional[str] = None
    active: Optional[bool] = None


class PatientBalance(BaseModel):
    """Patient balance summary."""
    patient_id: str
    total_paid: float = 0.0
    total_pending: float = 0.0
    total_cancelled: float = 0.0
    last_payment_date: Optional[datetime] = None
