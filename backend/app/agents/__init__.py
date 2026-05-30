"""Agents Package

This package contains the AI agent implementations for PsicoSecretary.
Includes the main secretary agent, specialized agents, and tool definitions.
"""

from .secretary import RorschSecretary
from .orchestrator import SecretaryOrchestrator
from .base_orchestrator import BaseOrchestrator
from .prompts import (
    get_secretary_description,
    get_secretary_system_prompt,
    get_secretary_additional_instructions,
)
from .models import AgentDelegationResult, AgentOrchestrationResult

# Specialized agents
from .specialized import (
    SchedulingAgent,
    PatientCareAgent,
    FinanceAgent,
    # DORMANT: ClinicalAgent disabled (2026-05-30)
    # ClinicalAgent,
)

__all__ = [
    # Main agents
    "RorschSecretary",
    "SecretaryOrchestrator",
    "BaseOrchestrator",
    # Prompts
    "get_secretary_description",
    "get_secretary_system_prompt",
    "get_secretary_additional_instructions",
    # Models
    "AgentDelegationResult",
    "AgentOrchestrationResult",
    # Specialized agents
    "SchedulingAgent",
    "PatientCareAgent",
    "FinanceAgent",
    # DORMANT:
    # "ClinicalAgent",
]
