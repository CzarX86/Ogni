from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Optional, List, Dict
from datetime import datetime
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
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class ContractSection(BaseModel):
    title: str
    content: str

class PatientContractAcceptance(BaseModel):
    section_index: int
    accepted: bool
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class UIPreferences(BaseModel):
    enableParticles: bool = True
    enableDepthEffect: bool = True
    themeMode: str = "soft-modern"
    orbStyle: str = "liquid" # liquid, rorschach, ferrofluid
    orbPosition: str = "navbar" # navbar, bottom-right
    sidebarCollapsed: bool = False
    enableScreensaver: bool = True
    screensaverTimeout: int = 60
    preferredPerspective: str = "psychologist" # owner, psychologist, patient

class PsychologistSettings(BaseModel):
    ai_model: str = "gpt-4o-mini"
    working_hours: Dict = {"start": "08:00", "end": "18:00"}
    cancellation_policy: str = "Padrão: 24h de antecedência para cancelamento gratuito."
    reminder_rules: List[Dict] = [
        {"type": "whatsapp", "timing": 24, "unit": "hours"},
        {"type": "whatsapp", "timing": 1, "unit": "hours"}
    ]
    availability: Dict = {}
    ui: UIPreferences = Field(default_factory=UIPreferences)

class Psychologist(BaseIDModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    crp: Optional[str] = None
    specialties: List[str] = []
    bio: Optional[str] = None
    setup_completed: bool = False
    settings: PsychologistSettings = Field(default_factory=PsychologistSettings)

from enum import Enum

class PaymentModality(str, Enum):
    PER_SESSION = "por_sessao"
    MONTHLY_PACKAGE = "pacote_mensal"

class PaymentTiming(str, Enum):
    BEFORE_CONSULTATION = "antes_da_consulta"
    AFTER_CONSULTATION = "apos_da_consulta"

class InvitationStatus(str, Enum):
    PENDING = "pendente"
    ACCEPTED = "aceito"
    EXPIRED = "expirado"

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
    date: datetime = Field(default_factory=datetime.utcnow)

class EvolutionNoteCreate(BaseModel):
    content: str

class FinancialRecordType(str):
    REVENUE = "receita"
    EXPENSE = "despesa"

class FinancialRecord(BaseIDModel):
    psychologist_id: Optional[str] = None
    patient_id: Optional[str] = None # Optional for general expenses
    appointment_id: Optional[str] = None # Link record to specific appointment
    amount: float
    description: str
    date: datetime = Field(default_factory=datetime.utcnow)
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

class AppointmentCreate(BaseModel):
    patient_id: str
    start_time: datetime
    type: str = "Presencial"
    notes: Optional[str] = None

class PatientBalance(BaseIDModel):
    patient_id: str
    psychologist_id: str
    sessions_allowed: int = 0
    sessions_used: int = 0
    balance_amount: float = 0.0 # For accounts with prepaid credit
    last_updated: datetime = Field(default_factory=datetime.utcnow)

class AIUsageLog(BaseIDModel):
    tenant_id: str # Psychologist.id
    agent_name: str
    function_name: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_cost_usd: float
    estimated_cost_brl: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class AuditLog(BaseIDModel):
    tenant_id: str
    user_id: str # The psychologist or IA
    action: str # CREATE, UPDATE, DELETE
    collection: str
    doc_id: str
    previous_state: Optional[Dict] = None
    new_state: Optional[Dict] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class Invitation(BaseIDModel):
    psychologist_id: str
    patient_id: Optional[str] = None
    token: str = Field(default_factory=lambda: str(uuid.uuid4()))
    patient_name: Optional[str] = None
    expires_at: datetime
    status: InvitationStatus = InvitationStatus.PENDING

    model_config = {
        "use_enum_values": True
    }

