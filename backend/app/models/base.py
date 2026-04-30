"""Base Models Module

Foundation models used across all domains.
"""
from pydantic import BaseModel, Field
from datetime import datetime, timezone
import uuid
import re
from typing import List, Optional


def validate_cpf_algo(cpf: str) -> bool:
    """Validate CPF using standard algorithm."""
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
    """Validate CNPJ using standard algorithm."""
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
    """Base model with automatic ID and timestamps."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ContractSection(BaseModel):
    """Contract section for patient agreements."""
    title: str
    content: str


class PatientContractAcceptance(BaseModel):
    """Patient contract acceptance record."""
    section_index: int
    accepted: bool
    timestamp: datetime


class UIPreferences(BaseModel):
    """UI Preferences for the application."""
    themeMode: str = "soft-modern"
    orbStyle: str = "liquid"
    orbPosition: str = "navbar"
    density: str = "comfortable"
    sidebarCollapsed: bool = False
    preferredPerspective: str = "psychologist"


class AIUIPermissions(BaseModel):
    """AI UI Permissions."""
    navigate: bool = False
    click: bool = False
    fill_form: bool = False


class AuditLog(BaseModel):
    """Audit log entry."""
    tenant_id: str
    user_id: str
    action: str
    collection: str
    doc_id: str
    previous_state: Optional[dict] = None
    new_state: Optional[dict] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
