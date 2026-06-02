"""Models Package

This package contains all Pydantic models and schemas used throughout the application.
Models are now organized by domain for better maintainability.

DEPRECATION NOTICE: Importing directly from app.models.schemas is deprecated.
Use domain-specific imports instead:
- from app.models.psychologist import Psychologist
- from app.models.patient import Patient
- from app.models.finance import FinancialRecord
- etc.
"""

import warnings

# Import from domain modules
from .base import (
    BaseIDModel,
    ContractSection,
    PatientContractAcceptance,
    UIPreferences,
    AIUIPermissions,
    AuditLog,
    validate_cpf_algo,
    validate_cnpj_algo,
)

from .psychologist import (
    Psychologist,
    PsychologistSubscription,
)
from .schemas import (
    PsychologistSettings,
)

from .patient import (
    Patient,
    PatientCreate,
    InvitationRegister,
)

from .appointments import (
    PaymentModality,
    PaymentTiming,
    InvitationStatus,
    InvitationCreate,
    AppointmentStatus,
    Appointment,
    AppointmentCreate,
    Invitation,
    normalize_appointment_type_label,
)

from .clinical import (
    EvolutionNote,
    EvolutionNoteCreate,
    FollowUpStatus,
    PatientFollowUp,
    PatientFollowUpCreate,
    PatientFollowUpUpdate,
    PreConsultationReport,
)

from .finance import (
    FinancialRecordType,
    FinancialRecord,
    FinancialRecordCreate,
    RecurringExpenseType,
    RecurringExpensePercentageBase,
    RecurringExpenseRecurrence,
    RecurringValuePoint,
    RecurringExpense,
    RecurringExpenseCreate,
    RecurringExpenseUpdate,
    PatientBalance,
)

from .ai import (
    AIUsageLog,
    AIToolCall,
    HLApprovalStatus,
    HLApprovalTask,
)

from .supervision import (
    SupervisionRequestStatus,
    SupervisionSessionStatus,
    SupervisionCaseBrief,
    SupervisionProfile,
    SupervisionProfileUpsert,
    SupervisionRequest,
    SupervisionRequestCreate,
    SupervisionMessage,
    SupervisionMessageCreate,
    SupervisionSession,
    SupervisionSlotUnlock,
)

# Show deprecation warning
warnings.warn(
    "Importing from app.models.schemas is deprecated. "
    "Please use domain-specific imports: "
    "from app.models.patient import Patient, "
    "from app.models.finance import FinancialRecord, etc.",
    DeprecationWarning,
    stacklevel=2,
)

__all__ = [
    # Base
    "BaseIDModel", "ContractSection", "PatientContractAcceptance",
    "UIPreferences", "AIUIPermissions", "AuditLog",
    "validate_cpf_algo", "validate_cnpj_algo",
    # Psychologist
    "Psychologist", "PsychologistSettings", "PsychologistSubscription",
    # Patient
    "Patient", "PatientCreate", "InvitationRegister",
    # Appointments
    "PaymentModality", "PaymentTiming", "InvitationStatus", "InvitationCreate",
    "AppointmentStatus", "Appointment", "AppointmentCreate", "Invitation",
    "normalize_appointment_type_label",
    # Clinical
    "EvolutionNote", "EvolutionNoteCreate", "FollowUpStatus",
    "PatientFollowUp", "PatientFollowUpCreate", "PatientFollowUpUpdate",
    "PreConsultationReport",
    # Finance
    "FinancialRecordType", "FinancialRecord", "FinancialRecordCreate",
    "RecurringExpenseType", "RecurringExpensePercentageBase", "RecurringExpenseRecurrence",
    "RecurringValuePoint", "RecurringExpense", "RecurringExpenseCreate",
    "RecurringExpenseUpdate", "PatientBalance",
    # AI
    "AIUsageLog", "AIToolCall", "HLApprovalStatus", "HLApprovalTask",
    # Supervision
    "SupervisionRequestStatus", "SupervisionSessionStatus", "SupervisionCaseBrief",
    "SupervisionProfile", "SupervisionProfileUpsert", "SupervisionRequest",
    "SupervisionRequestCreate", "SupervisionMessage", "SupervisionMessageCreate",
    "SupervisionSession", "SupervisionSlotUnlock",
]
