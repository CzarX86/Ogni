from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Optional, List, Dict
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
    timezone: str = "America/Sao_Paulo"
    consultation_duration_minutes: int = 50
    cancellation_policy: str = "Padrão: 24h de antecedência para cancelamento gratuito."
    reminder_rules: List[Dict] = [
        {"type": "whatsapp", "timing": 24, "unit": "hours"},
        {"type": "whatsapp", "timing": 1, "unit": "hours"}
    ]
    availability: Dict = {}
    ui: UIPreferences = Field(default_factory=UIPreferences)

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
    # Payment modality fields
    payment_modality: Optional[PaymentModality] = PaymentModality.PER_SESSION
    payment_timing: Optional[PaymentTiming] = PaymentTiming.AFTER_CONSULTATION
    # Discount value used when therapist misses a session in a monthly package
    session_discount_value: Optional[float] = None 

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
    # Payment modality fields
    payment_modality: Optional[PaymentModality] = PaymentModality.PER_SESSION
    payment_timing: Optional[PaymentTiming] = PaymentTiming.AFTER_CONSULTATION
    session_discount_value: Optional[float] = None
    contract_acceptance: List[PatientContractAcceptance] = []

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

class RecurringExpenseType(str):
    FIXED = "fixo"
    PERCENTAGE = "percentual"

class RecurringExpense(BaseIDModel):
    psychologist_id: Optional[str] = None
    description: str
    amount: float = 0.0
    type: str = RecurringExpenseType.FIXED
    percentage: Optional[float] = None # For percentage based on total revenue

class RecurringExpenseCreate(BaseModel):
    """Lightweight input model for creating recurring expenses from frontend."""
    description: str
    amount: float = 0.0
    type: str = RecurringExpenseType.FIXED
    percentage: Optional[float] = None

class FinancialRecordCreate(BaseModel):
    """Lightweight input model for creating financial records from frontend."""
    description: str
    amount: float = 0.0
    type: str = FinancialRecordType.REVENUE
    date: Optional[datetime] = None
    patient_id: Optional[str] = None
    appointment_id: Optional[str] = None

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
