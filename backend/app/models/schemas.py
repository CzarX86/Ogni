from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import uuid
import re

def validate_cpf_algo(cpf: str) -> bool:
    cpf = re.sub(r'[^0-9]', '', cpf)
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False

    for i in range(9, 11):
        value = sum((int(cpf[num]) * ((i + 1) - num) for num in range(0, i)))
        digit = ((value * 10) % 11) % 10
        if digit != int(cpf[i]):
            return False
    return True

def validate_cnpj_algo(cnpj: str) -> bool:
    cnpj = re.sub(r'[^0-9]', '', cnpj)
    if len(cnpj) != 14 or cnpj == cnpj[0] * 14:
        return False

    weights_first = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    weights_second = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]

    for i, weights in enumerate([weights_first, weights_second], 12):
        value = sum(int(cnpj[num]) * weights[num] for num in range(i))
        digit = (value % 11)
        digit = 0 if digit < 2 else 11 - digit
        if digit != int(cnpj[i]):
            return False
    return True

class BaseIDModel(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ContractSection(BaseModel):
    title: str
    content: str

class PatientContractAcceptance(BaseModel):
    section_index: int
    accepted: bool
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UIPreferences(BaseModel):
    themeMode: str = "soft-modern"
    orbStyle: str = "liquid" # liquid, rorschach
    orbPosition: str = "navbar" # navbar, bottom-right
    density: str = "comfortable" # compact, comfortable, spacious
    sidebarCollapsed: bool = False
    preferredPerspective: str = "psychologist" # owner, psychologist, patient

    @field_validator("density")
    @classmethod
    def validate_density(cls, v: str) -> str:
        if v not in {"compact", "comfortable", "spacious"}:
            return "comfortable"
        return v

class AIUIPermissions(BaseModel):
    navigate: bool = False
    click: bool = False
    fill_form: bool = False

class PsychologistSettings(BaseModel):
    ai_model: str = "gpt-4o-mini"
    ai_model_routing: Dict[str, str] = {}
    ai_ui_permissions: AIUIPermissions = Field(default_factory=AIUIPermissions)
    appointment_mode: str = "hybrid"  # online, presencial, hybrid
    working_hours: Dict = {"start": "08:00", "end": "18:00"}
    base_contract: List[ContractSection] = Field(default_factory=lambda: [
        ContractSection(
            title="Honorários e Pagamento",
            content="As sessões devem ser pagas mensalmente...",
        ),
        ContractSection(
            title="Sigilo Profissional",
            content="Todo o conteúdo discutido em sessão é estritamente confidencial...",
        ),
    ])
    timezone: str = "America/Sao_Paulo"
    consultation_duration_minutes: int = 50
    cancellation_policy: str = "Padrão: 24h de antecedência para cancelamento gratuito."
    cancellation_window_hours: int = 24
    reminder_rules: List[Dict] = [
        {"type": "whatsapp", "timing": 24, "unit": "hours"},
        {"type": "whatsapp", "timing": 1, "unit": "hours"}
    ]
    availability: Dict = {}
    whatsapp: Dict[str, Any] = Field(default_factory=dict)
    ui: UIPreferences = Field(default_factory=UIPreferences)
    ui_by_perspective: Dict[str, UIPreferences] = Field(default_factory=dict)

    @field_validator("consultation_duration_minutes")
    @classmethod
    def validate_consultation_duration(cls, v: int) -> int:
        if v < 30 or v > 120:
            raise ValueError("consultation_duration_minutes deve estar entre 30 e 120")
        return v

    @field_validator("appointment_mode")
    @classmethod
    def validate_appointment_mode(cls, v: str) -> str:
        normalized = (v or "").strip().lower()
        if normalized not in {"online", "presencial", "hybrid"}:
            return "hybrid"
        return normalized

class PsychologistSubscription(BaseModel):
    plan_name: str = "Plano Professional"
    status: str = "inactive"  # active, trialing, past_due, canceled, inactive
    billing_cycle: str = "monthly"  # monthly, yearly
    amount: float = 0.0
    currency: str = "BRL"
    platform_plan_code: Optional[str] = None
    payment_mode: str = "mock"
    payment_fee_included: bool = False
    checkout_fee_percent: float = 2.99
    included_tokens_monthly: int = 180000
    token_overage_unit_price: float = 0.000028
    accountant_payout_fee_percent: float = 1.50
    ai_feature_prices: Dict[str, float] = Field(default_factory=dict)
    started_at: Optional[str] = None
    next_billing_date: Optional[str] = None
    trial_ends_at: Optional[str] = None
    cancel_at_period_end: bool = False
    payment_method_brand: Optional[str] = None
    payment_method_last4: Optional[str] = None
    customer_portal_url: Optional[str] = None

class Psychologist(BaseIDModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    crp: Optional[str] = None
    specialties: List[str] = []
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    avatar_source: Optional[str] = None
    avatar_custom_url: Optional[str] = None
    avatar_whatsapp_url: Optional[str] = None
    avatar_email_url: Optional[str] = None
    setup_completed: bool = False
    settings: PsychologistSettings = Field(default_factory=PsychologistSettings)
    subscription: PsychologistSubscription = Field(default_factory=PsychologistSubscription)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        stripped = v.strip()
        if not stripped:
            return None
        return stripped

from enum import Enum

class PaymentModality(str, Enum):
    PER_SESSION = "por_sessao"
    MONTHLY_PACKAGE = "pacote_mensal"

class PaymentTiming(str, Enum):
    BEFORE_CONSULTATION = "antes_da_consulta"
    AFTER_CONSULTATION = "apos_da_consulta"

PAYMENT_TIMING_ALIASES = {
    "antes_consulta": PaymentTiming.BEFORE_CONSULTATION.value,
    "antes_da_consulta": PaymentTiming.BEFORE_CONSULTATION.value,
    "before_consultation": PaymentTiming.BEFORE_CONSULTATION.value,
    "apos_consulta": PaymentTiming.AFTER_CONSULTATION.value,
    "apos_da_consulta": PaymentTiming.AFTER_CONSULTATION.value,
    "after_consultation": PaymentTiming.AFTER_CONSULTATION.value,
}

class InvitationStatus(str, Enum):
    PENDING = "pendente"
    ACCEPTED = "aceito"
    EXPIRED = "expirado"

class InvitationCreate(BaseModel):
    patient_name: Optional[str] = None
    patient_id: Optional[str] = None
    expires_in_hours: int = 48

class InvitationRegister(BaseModel):
    name: str
    phone: str
    email: Optional[EmailStr] = None
    birth_date: Optional[str] = None
    cpf: Optional[str] = None
    avatar_custom_url: Optional[str] = None
    lgpd_consent: bool = False
    lgpd_consent_version: Optional[str] = None

    @field_validator("cpf")
    @classmethod
    def validate_cpf(cls, v: Optional[str]) -> Optional[str]:
        if not v:
            return v
        clean_v = re.sub(r'[^0-9]', '', v)
        if len(clean_v) == 11:
            if not validate_cpf_algo(clean_v):
                raise ValueError("CPF inválido")
        elif len(clean_v) == 14:
            if not validate_cnpj_algo(clean_v):
                raise ValueError("CNPJ inválido")
        else:
            raise ValueError("Documento deve ter 11 (CPF) ou 14 (CNPJ) dígitos")
        return v

    @field_validator("lgpd_consent")
    @classmethod
    def validate_lgpd_consent(cls, v: bool) -> bool:
        if v is not True:
            raise ValueError("Você precisa concordar com o tratamento de dados pessoais")
        return v

class Patient(BaseIDModel):
    psychologist_id: str  # Foreign Key to Psychologist.id
    name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    birth_date: Optional[str] = None
    cpf: Optional[str] = None
    address: Optional[str] = None
    occupation: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    notes: Optional[str] = None
    lgpd_consent: Optional[bool] = None
    lgpd_consent_at: Optional[datetime] = None
    lgpd_consent_version: Optional[str] = None
    registration_source: Optional[str] = None
    invitation_id: Optional[str] = None
    avatar_url: Optional[str] = None
    avatar_source: Optional[str] = None
    avatar_custom_url: Optional[str] = None
    avatar_whatsapp_url: Optional[str] = None
    avatar_email_url: Optional[str] = None
    # Payment and contract fields
    modality: Optional[str] = "Particular" # Particular, Convênio, Social
    contract_status: Optional[str] = "Pendente" # Pendente, Assinado
    value_per_session: float = 0.0
    value_per_month: Optional[float] = None # Used for fixed monthly packages
    recurrence: Optional[str] = "Semanal" # Semanal, Quinzenal, Mensal
    discharge_date: Optional[str] = None
    contract_acceptance: List[PatientContractAcceptance] = []
    default_appointment: Optional[Dict] = None
    # Payment modality fields
    payment_modality: Optional[PaymentModality] = PaymentModality.PER_SESSION
    payment_timing: Optional[PaymentTiming] = PaymentTiming.AFTER_CONSULTATION
    # Discount value used when therapist misses a session in a monthly package
    session_discount_value: Optional[float] = None
    active: bool = True
    archived_at: Optional[datetime] = None
    archive_reason: Optional[str] = None

    model_config = {
        "use_enum_values": True
    }

    @field_validator("payment_modality", mode="before")
    @classmethod
    def normalize_payment_modality(cls, v):
        if v is None:
            return PaymentModality.PER_SESSION.value
        if isinstance(v, PaymentModality):
            return v.value
        if isinstance(v, str):
            normalized = v.strip().lower()
            if normalized in {item.value for item in PaymentModality}:
                return normalized
        return PaymentModality.PER_SESSION.value

    @field_validator("payment_timing", mode="before")
    @classmethod
    def normalize_payment_timing(cls, v):
        if v is None:
            return PaymentTiming.AFTER_CONSULTATION.value
        if isinstance(v, PaymentTiming):
            return v.value
        if isinstance(v, str):
            normalized = PAYMENT_TIMING_ALIASES.get(v.strip().lower(), v.strip().lower())
            if normalized in {item.value for item in PaymentTiming}:
                return normalized
        return PaymentTiming.AFTER_CONSULTATION.value

class PatientUpdate(BaseModel):
    """Updatable patient fields. Explicitly OMIT psychologist_id and id."""
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    birth_date: Optional[str] = None
    cpf: Optional[str] = None
    address: Optional[str] = None
    occupation: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    notes: Optional[str] = None
    lgpd_consent: Optional[bool] = None
    lgpd_consent_at: Optional[datetime] = None
    lgpd_consent_version: Optional[str] = None
    avatar_custom_url: Optional[str] = None
    # Payment and contract fields
    modality: Optional[str] = None
    contract_status: Optional[str] = None
    value_per_session: Optional[float] = None
    value_per_month: Optional[float] = None
    recurrence: Optional[str] = None
    discharge_date: Optional[str] = None
    payment_modality: Optional[PaymentModality] = None
    payment_timing: Optional[PaymentTiming] = None
    session_discount_value: Optional[float] = None
    active: Optional[bool] = None
    default_appointment: Optional[Dict] = None
    archived_at: Optional[datetime] = None
    archive_reason: Optional[str] = None

    model_config = {
        "use_enum_values": True
    }

    @field_validator("payment_timing", mode="before")
    @classmethod
    def normalize_payment_timing(cls, v):
        if v is None:
            return v
        if isinstance(v, PaymentTiming):
            return v.value
        if isinstance(v, str):
            normalized = PAYMENT_TIMING_ALIASES.get(v.strip().lower(), v.strip().lower())
            if normalized in {item.value for item in PaymentTiming}:
                return normalized
        return v


class PatientCreate(BaseModel):
    name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    birth_date: Optional[str] = None
    cpf: Optional[str] = None
    address: Optional[str] = None
    occupation: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    notes: Optional[str] = None
    avatar_custom_url: Optional[str] = None
    # Payment and contract fields
    modality: Optional[str] = "Particular"
    contract_status: Optional[str] = "Pendente"
    value_per_session: float = 0.0
    value_per_month: Optional[float] = None
    recurrence: Optional[str] = "Semanal"
    discharge_date: Optional[str] = None
    default_appointment: Optional[Dict] = None
    # Payment modality fields
    payment_modality: Optional[PaymentModality] = PaymentModality.PER_SESSION
    payment_timing: Optional[PaymentTiming] = PaymentTiming.AFTER_CONSULTATION
    session_discount_value: Optional[float] = None
    contract_acceptance: List[PatientContractAcceptance] = []
    archived_at: Optional[datetime] = None
    archive_reason: Optional[str] = None

    model_config = {
        "use_enum_values": True
    }

    @field_validator("payment_timing", mode="before")
    @classmethod
    def normalize_payment_timing(cls, v):
        if v is None:
            return PaymentTiming.AFTER_CONSULTATION.value
        if isinstance(v, PaymentTiming):
            return v.value
        if isinstance(v, str):
            normalized = PAYMENT_TIMING_ALIASES.get(v.strip().lower(), v.strip().lower())
            if normalized in {item.value for item in PaymentTiming}:
                return normalized
        return PaymentTiming.AFTER_CONSULTATION.value

    @field_validator("cpf")
    @classmethod
    def validate_cpf(cls, v: Optional[str]) -> Optional[str]:
        if not v:
            return v
        clean_v = re.sub(r'[^0-9]', '', v)
        if len(clean_v) == 11:
            if not validate_cpf_algo(clean_v):
                raise ValueError("CPF inválido")
        elif len(clean_v) == 14:
            if not validate_cnpj_algo(clean_v):
                raise ValueError("CNPJ inválido")
        else:
            raise ValueError("Documento deve ter 11 (CPF) ou 14 (CNPJ) dígitos")
        return v

class EvolutionNote(BaseIDModel):
    patient_id: str
    psychologist_id: str
    content: str
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source: str = "manual"  # manual | ai_assisted
    ai_draft_id: Optional[str] = None
    ai_prompt_version: Optional[str] = None
    ai_model_id: Optional[str] = None
    ai_generated_content_hash: Optional[str] = None
    therapist_approved: Optional[bool] = None
    therapist_approved_at: Optional[datetime] = None
    therapist_edits_diff: Optional[Dict] = None

class EvolutionNoteCreate(BaseModel):
    content: str
    source: Optional[str] = "manual"
    ai_draft_id: Optional[str] = None
    ai_prompt_version: Optional[str] = None
    ai_model_id: Optional[str] = None
    ai_generated_content_hash: Optional[str] = None

class FollowUpStatus(str, Enum):
    ACTIVE = "ativo"
    PAUSED = "pausado"
    COMPLETED = "concluido"
    CANCELED = "cancelado"

class PatientFollowUp(BaseIDModel):
    psychologist_id: str
    patient_id: str
    title: str
    description: Optional[str] = None
    target_value: Optional[float] = None
    current_value: Optional[float] = 0.0
    unit: Optional[str] = None
    frequency: Optional[str] = "semanal"
    due_date: Optional[datetime] = None
    status: FollowUpStatus = FollowUpStatus.ACTIVE
    source: str = "manual"  # manual | ai
    source_note_id: Optional[str] = None
    last_update_note: Optional[str] = None

    model_config = {
        "use_enum_values": True
    }

class PatientFollowUpCreate(BaseModel):
    title: str
    description: Optional[str] = None
    target_value: Optional[float] = None
    current_value: Optional[float] = 0.0
    unit: Optional[str] = None
    frequency: Optional[str] = "semanal"
    due_date: Optional[datetime] = None
    status: FollowUpStatus = FollowUpStatus.ACTIVE
    source: str = "manual"
    source_note_id: Optional[str] = None

    model_config = {
        "use_enum_values": True
    }

class PatientFollowUpUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    target_value: Optional[float] = None
    current_value: Optional[float] = None
    unit: Optional[str] = None
    frequency: Optional[str] = None
    due_date: Optional[datetime] = None
    status: Optional[FollowUpStatus] = None
    last_update_note: Optional[str] = None

    model_config = {
        "use_enum_values": True
    }

class ClinicalNote(BaseIDModel):
    psychologist_id: str
    patient_id: str
    type: str
    body: Dict[str, Any]

class ClinicalNoteCreate(BaseModel):
    body: Dict[str, Any]
    type: str = "evolution"
    ai_draft_id: Optional[str] = None
    ai_prompt_version: Optional[str] = None
    ai_model_id: Optional[str] = None
    ai_generated_content_hash: Optional[str] = None
    appointment_id: Optional[str] = None

class ClinicalNoteUpdate(BaseModel):
    body: Optional[Dict[str, Any]] = None
    type: Optional[str] = None

class ClinicalNoteSearchResult(BaseModel):
    id: str
    patient_id: str
    patient_name: Optional[str] = None
    body: Dict[str, Any]
    type: str
    similarity: float
    created_at: datetime


class FinancialRecordType(str):
    REVENUE = "receita"
    EXPENSE = "despesa"

class FinancialRecord(BaseIDModel):
    psychologist_id: Optional[str] = None
    patient_id: Optional[str] = None # Optional for general expenses
    appointment_id: Optional[str] = None # Link record to specific appointment
    amount: float
    description: str
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    type: str = FinancialRecordType.REVENUE
    payment_transaction_id: Optional[str] = None
    payment_flow_type: Optional[str] = None
    payment_mode: Optional[str] = None
    payment_status: Optional[str] = None
    payment_confirmed_at: Optional[datetime] = None
    payment_confirmation_hash: Optional[str] = None
    payment_signature: Optional[str] = None
    payment_integrity_ok: Optional[bool] = None

class RecurringExpenseType(str):
    FIXED = "fixo"
    PERCENTAGE = "percentual"

class RecurringExpensePercentageBase(str):
    REVENUE = "faturamento"
    GROSS_PROFIT = "lucro_bruto"
    NET_PROFIT = "lucro_liquido"

class RecurringExpenseRecurrence(str):
    MONTHLY = "mensal"
    BIMONTHLY = "bimestral"
    QUARTERLY = "trimestral"
    SEMIANNUAL = "semestral"
    ANNUAL = "anual"

class RecurringValuePoint(BaseModel):
    value: float
    valid_from: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class RecurringExpense(BaseIDModel):
    psychologist_id: Optional[str] = None
    description: str
    preset_key: Optional[str] = None
    enabled: bool = True
    recurrence: str = RecurringExpenseRecurrence.MONTHLY
    due_day: Optional[int] = None
    amount: float = 0.0
    type: str = RecurringExpenseType.FIXED
    percentage: Optional[float] = None # For percentage based on total revenue
    percentage_base: str = RecurringExpensePercentageBase.REVENUE
    amount_history: List[RecurringValuePoint] = Field(default_factory=list)
    percentage_history: List[RecurringValuePoint] = Field(default_factory=list)

class RecurringExpenseCreate(BaseModel):
    """Lightweight input model for creating recurring expenses from frontend."""
    description: str
    preset_key: Optional[str] = None
    enabled: bool = True
    recurrence: str = RecurringExpenseRecurrence.MONTHLY
    due_day: Optional[int] = None
    amount: float = 0.0
    type: str = RecurringExpenseType.FIXED
    percentage: Optional[float] = None
    percentage_base: str = RecurringExpensePercentageBase.REVENUE
    value_valid_from: Optional[datetime] = None

class RecurringExpenseUpdate(BaseModel):
    description: Optional[str] = None
    enabled: Optional[bool] = None
    recurrence: Optional[str] = None
    due_day: Optional[int] = None
    type: Optional[str] = None
    percentage_base: Optional[str] = None
    amount: Optional[float] = None
    percentage: Optional[float] = None
    value_valid_from: Optional[datetime] = None

class FinancialRecordCreate(BaseModel):
    """Lightweight input model for creating financial records from frontend."""
    description: str
    amount: float = 0.0
    type: str = FinancialRecordType.REVENUE
    date: Optional[datetime] = None
    patient_id: Optional[str] = None
    appointment_id: Optional[str] = None
    payment_transaction_id: Optional[str] = None
    payment_flow_type: Optional[str] = None
    payment_mode: Optional[str] = None
    payment_status: Optional[str] = None
    payment_confirmation_hash: Optional[str] = None
    payment_signature: Optional[str] = None

class AppointmentStatus(str):
    DRAFT = "draft"
    PENDING_CONFIRMATION = "pending_confirmation"
    CONFIRMED = "confirmed"
    CANCELED = "canceled"
    COMPLETED = "completed"
    NOSHOW = "noshow"
    PAID = "pago" # Added explicit PAID status for tracking


def normalize_appointment_type_label(value: Optional[str]) -> str:
    normalized = (value or "").strip().lower()
    if normalized == "online":
        return "Online"
    if normalized in {"presencial", "in_person", "in-person", "presential"}:
        return "Presencial"
    return "Presencial"


class Appointment(BaseIDModel):
    psychologist_id: str
    patient_id: str
    patient_name: Optional[str] = None
    start_time: datetime
    end_time: datetime
    status: str = AppointmentStatus.PENDING_CONFIRMATION
    type: str = "Presencial" # Replaced is_online with type
    meeting_link: Optional[str] = None
    payment_required: bool = False
    payment_confirmed: bool = False
    payment_proof_url: Optional[str] = None
    amount: float = 0.0
    clinical_note_id: Optional[str] = None
    cancelled_by: Optional[str] = None
    cancelled_at: Optional[datetime] = None
    is_justified: bool = False

    @field_validator("type", mode="before")
    @classmethod
    def normalize_type(cls, v: Optional[str]) -> str:
        return normalize_appointment_type_label(v)

class AppointmentCreate(BaseModel):
    patient_id: str
    start_time: datetime
    type: str = "Presencial"
    notes: Optional[str] = None

    @field_validator("type", mode="before")
    @classmethod
    def normalize_type(cls, v: Optional[str]) -> str:
        return normalize_appointment_type_label(v)

class PatientBalance(BaseIDModel):
    patient_id: str
    psychologist_id: str
    sessions_allowed: int = 0
    sessions_used: int = 0
    balance_amount: float = 0.0 # For accounts with prepaid credit
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class AIUsageLog(BaseIDModel):
    tenant_id: str # Psychologist.id
    user_id: Optional[str] = None
    agent_name: str
    function_name: str
    call_type: Optional[str] = None # chat, user_automation, background
    context_type: Optional[str] = None # chat, ai_draft, etc
    context_id: Optional[str] = None
    input_text: Optional[str] = None
    output_text: Optional[str] = None
    input_preview: Optional[str] = None
    output_preview: Optional[str] = None
    metadata: Optional[Dict] = None
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_cost_usd: float
    estimated_cost_brl: float
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AIToolCall(BaseIDModel):
    tenant_id: str
    user_id: Optional[str] = None
    agent_name: str
    tool_name: str
    tool_args_preview: Optional[str] = None
    result_preview: Optional[str] = None
    duration_ms: float = 0.0
    success: bool = True
    error_message: Optional[str] = None
    trace_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class HLApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


class HLApprovalTask(BaseIDModel):
    tenant_id: str
    requester_id: str
    approval_type: str
    status: HLApprovalStatus = HLApprovalStatus.PENDING
    source_agent: Optional[str] = None
    context_type: Optional[str] = None
    context_id: Optional[str] = None
    payload: Dict[str, Any] = Field(default_factory=dict)
    reason: Optional[str] = None
    decision_by: Optional[str] = None
    decision_note: Optional[str] = None
    decided_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None

    model_config = {
        "use_enum_values": True
    }

class AuditLog(BaseIDModel):
    tenant_id: str
    user_id: str # The psychologist or IA
    action: str # CREATE, UPDATE, DELETE
    collection: str
    doc_id: str
    previous_state: Optional[Dict] = None
    new_state: Optional[Dict] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PreConsultationReport(BaseIDModel):
    tenant_id: str
    patient_id: str
    appointment_id: str
    report: Dict
    report_markdown: str
    model: Optional[str] = None
    provider: Optional[str] = None
    notes_count: int = 0
    status: str = "draft"

class Invitation(BaseIDModel):
    psychologist_id: str
    patient_id: Optional[str] = None
    token: str = Field(default_factory=lambda: str(uuid.uuid4()))
    patient_name: Optional[str] = None
    expires_at: datetime
    status: InvitationStatus = InvitationStatus.PENDING
    accepted_at: Optional[datetime] = None

    model_config = {
        "use_enum_values": True
    }


class SupervisionRequestStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELED = "canceled"


class SupervisionSessionStatus(str, Enum):
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELED = "canceled"
    NO_SHOW = "no_show"


class SupervisionCaseBrief(BaseModel):
    presenting_context: str = Field(..., min_length=10, max_length=3000)
    supervision_goal: str = Field(..., min_length=10, max_length=1500)
    hypotheses: List[str] = Field(default_factory=list)
    questions: List[str] = Field(default_factory=list)
    interventions_tried: List[str] = Field(default_factory=list)
    urgency: str = Field(default="normal", max_length=40)

    @field_validator("hypotheses", "questions", "interventions_tried", mode="before")
    @classmethod
    def normalize_string_list(cls, v: Any) -> List[str]:
        if v is None:
            return []
        values = v if isinstance(v, list) else [v]
        out: List[str] = []
        for item in values:
            if not isinstance(item, str):
                continue
            cleaned = item.strip()
            if cleaned and cleaned not in out:
                out.append(cleaned[:300])
        return out


class SupervisionProfile(BaseModel):
    id: str
    psychologist_id: str
    display_name: str
    crp: Optional[str] = None
    specialties: List[str] = Field(default_factory=list)
    approaches: List[str] = Field(default_factory=list)
    audiences: List[str] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=lambda: ["pt-BR"])
    education: List[str] = Field(default_factory=list)
    experiences: List[str] = Field(default_factory=list)
    experience_years: Optional[int] = None
    supervision_years: Optional[int] = None
    modalities: List[str] = Field(default_factory=lambda: ["online"])
    timezone: str = "America/Sao_Paulo"
    city: Optional[str] = None
    bio_short: str = ""
    response_sla_hours: int = 24
    visibility_consent: bool = False
    visibility_consent_at: Optional[datetime] = None
    is_active: bool = False
    profile_completion_score: int = 0
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator(
        "specialties",
        "approaches",
        "audiences",
        "languages",
        "education",
        "experiences",
        "modalities",
        mode="before",
    )
    @classmethod
    def normalize_profile_lists(cls, v: Any) -> List[str]:
        if v is None:
            return []
        values = v if isinstance(v, list) else [v]
        out: List[str] = []
        for item in values:
            if not isinstance(item, str):
                continue
            cleaned = item.strip()
            if cleaned and cleaned not in out:
                out.append(cleaned[:200])
        return out

    @field_validator("response_sla_hours", mode="before")
    @classmethod
    def normalize_response_sla(cls, v: Any) -> int:
        try:
            value = int(v)
        except Exception:
            return 24
        if value < 1:
            return 1
        if value > 168:
            return 168
        return value


class SupervisionProfileUpsert(BaseModel):
    display_name: str = Field(..., min_length=3, max_length=140)
    specialties: List[str] = Field(default_factory=list)
    approaches: List[str] = Field(default_factory=list)
    audiences: List[str] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=lambda: ["pt-BR"])
    education: List[str] = Field(default_factory=list)
    experiences: List[str] = Field(default_factory=list)
    experience_years: Optional[int] = Field(default=None, ge=0, le=60)
    supervision_years: Optional[int] = Field(default=None, ge=0, le=60)
    modalities: List[str] = Field(default_factory=lambda: ["online"])
    timezone: Optional[str] = Field(default="America/Sao_Paulo", max_length=80)
    city: Optional[str] = Field(default=None, max_length=120)
    bio_short: str = Field(default="", min_length=20, max_length=4000)
    response_sla_hours: int = Field(default=24, ge=1, le=168)
    visibility_consent: bool = False
    is_active: bool = False

    @field_validator(
        "specialties",
        "approaches",
        "audiences",
        "languages",
        "education",
        "experiences",
        "modalities",
        mode="before",
    )
    @classmethod
    def normalize_upsert_lists(cls, v: Any) -> List[str]:
        if v is None:
            return []
        values = v if isinstance(v, list) else [v]
        out: List[str] = []
        for item in values:
            if not isinstance(item, str):
                continue
            cleaned = item.strip()
            if cleaned and cleaned not in out:
                out.append(cleaned[:200])
        return out


class SupervisionRequest(BaseModel):
    id: str
    requester_id: str
    supervisor_id: str
    status: SupervisionRequestStatus = SupervisionRequestStatus.PENDING
    requested_modality: str = "online"
    urgency: str = "normal"
    tags: List[str] = Field(default_factory=list)
    case_brief_structured: SupervisionCaseBrief
    consent_confirmed: bool = False
    pii_scan: Dict[str, Any] = Field(default_factory=dict)
    proposed_slots: List[datetime] = Field(default_factory=list)
    unlocked_blocked_slots: List[Dict[str, Any]] = Field(default_factory=list)
    selected_slot: Optional[datetime] = None
    session_id: Optional[str] = None
    last_message_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {
        "use_enum_values": True
    }


class SupervisionRequestCreate(BaseModel):
    supervisor_id: str = Field(..., min_length=3, max_length=180)
    requested_modality: str = Field(default="online", max_length=40)
    urgency: str = Field(default="normal", max_length=40)
    tags: List[str] = Field(default_factory=list)
    case_brief_structured: SupervisionCaseBrief
    consent_confirmed: bool = False
    proposed_slots: List[datetime] = Field(default_factory=list)

    @field_validator("tags", mode="before")
    @classmethod
    def normalize_tags(cls, v: Any) -> List[str]:
        if v is None:
            return []
        values = v if isinstance(v, list) else [v]
        out: List[str] = []
        for item in values:
            if not isinstance(item, str):
                continue
            cleaned = item.strip()
            if cleaned and cleaned not in out:
                out.append(cleaned[:120])
        return out


class SupervisionMessage(BaseModel):
    id: str
    request_id: str
    author_id: str
    author_role: str
    message: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SupervisionMessageCreate(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)


class SupervisionSession(BaseModel):
    id: str
    request_id: str
    requester_id: str
    supervisor_id: str
    start_time: datetime
    end_time: datetime
    modality: str = "online"
    external_meeting_link: Optional[str] = None
    status: SupervisionSessionStatus = SupervisionSessionStatus.SCHEDULED
    reminders: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {
        "use_enum_values": True
    }


class SupervisionSlotUnlock(BaseModel):
    id: str
    request_id: str
    supervisor_id: str
    slot_time: datetime
    reason: Optional[str] = None
    expires_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AgentJobStatus:
    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    DEAD_LETTER = "dead_letter"
    CANCELED = "canceled"


class AgentActionPlan(BaseModel):
    action_id: str
    type: str
    payload: Optional[Dict[str, Any]] = None
    criticality: str = "normal"
    depends_on: Optional[List[str]] = None
    idempotency_key: Optional[str] = None


class AgentActionResult(BaseModel):
    action_id: str
    type: str
    status: str
    ok: bool
    queued_retry: bool = False
    error: Optional[str] = None
    data: Dict[str, Any] = Field(default_factory=dict)
    started_at: datetime
    completed_at: Optional[datetime] = None
