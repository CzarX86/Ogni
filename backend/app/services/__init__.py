"""Services Package"""

from .auth import get_current_user, is_owner, is_accountant, resolve_tenant_id
from .agent_manager import AgentManager, get_agent_manager
from .prompt_registry import get_prompt_text, get_prompt_lines, render_prompt_template, get_prompt_override, save_prompt_override, clear_prompt_override, get_prompt_definition, create_prompt_definition, list_prompt_definitions
from .ai_execution import run_with_deadline, run_sync_with_deadline, AIExecutionDeadlineError, AIExecutionAttemptsExhaustedError
from .ai_model_factory import create_ai_model
from .model_router import resolve_model_for_task
from .evolution_ai import EvolutionAI
from .bio_generator import BioGeneratorService, get_bio_generator_service
from .agent_action_executor import AgentActionExecutor
from .whatsapp_service import whatsapp_service
from .whatsapp_dispatcher import whatsapp_dispatcher
from .email_service import email_service
from .webpush_service import webpush_service
from .billing_catalog import get_billing_catalog, resolve_plan_pricing, get_plan_by_code
from .feature_access import resolve_feature_access
from .context_cache import context_cache
from .parallel_tool_executor import get_parallel_executor, ContextGatherer
from .health_check import get_health_check_service
from .rate_limiter import enforce_rate_limit, RateLimitExceeded
from .avatar_resolver import build_patient_avatar_fields, build_psychologist_avatar_fields
from .calendar_links import build_google_calendar_link
from .embedding_service import generate_embedding, flatten_note_body

# === DORMANT services (disabled 2026-05-30 — see .planning/notes/system-module-inventory.md) ===
# from .usage_tracker import UsageTrackingService, usage_tracker
# from .clinical_ai import ClinicalAI, ClinicalAIUnavailableError, ClinicalAIResponseError
# from .pre_consultation_pipeline import PreConsultationPipeline
# from .agentos import attach_agentos, AgentOSConfig
# from .approval_manager import approval_manager
# from .orb_branding import load_orb_branding_config, save_orb_branding_config
# from .supervision_privacy_guard import inspect_case_payload

__all__ = [
    "get_current_user", "is_owner", "is_accountant", "resolve_tenant_id",
    "AgentManager", "get_agent_manager",
    "get_prompt_text", "get_prompt_lines", "render_prompt_template", "get_prompt_override", "save_prompt_override", "clear_prompt_override", "get_prompt_definition", "create_prompt_definition", "list_prompt_definitions",
    "run_with_deadline", "run_sync_with_deadline", "AIExecutionDeadlineError", "AIExecutionAttemptsExhaustedError",
    "create_ai_model", "resolve_model_for_task",
    "EvolutionAI", "BioGeneratorService", "get_bio_generator_service",
    "AgentActionExecutor",
    "whatsapp_service", "whatsapp_dispatcher", "email_service", "webpush_service",
    "get_billing_catalog", "resolve_plan_pricing", "get_plan_by_code",
    "resolve_feature_access",
    "context_cache", "get_parallel_executor", "ContextGatherer",
    "get_health_check_service", "enforce_rate_limit", "RateLimitExceeded",
    "build_patient_avatar_fields", "build_psychologist_avatar_fields", "build_google_calendar_link",
    # DORMANT:
    # "UsageTrackingService", "usage_tracker",
    # "ClinicalAI", "ClinicalAIUnavailableError", "ClinicalAIResponseError", "PreConsultationPipeline",
    # "attach_agentos", "AgentOSConfig",
    # "approval_manager",
    # "load_orb_branding_config", "save_orb_branding_config",
    # "inspect_case_payload",
    "generate_embedding", "flatten_note_body",
]
