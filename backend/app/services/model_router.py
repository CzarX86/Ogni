from typing import Dict, Optional, Any
import os

from app.models.schemas import Psychologist
from app.services.supabase import get_supabase_client
from app.services.prompt_registry import ensure_prompt_definition, get_prompt_model_override


def _normalize_model_id(model_id: Optional[str]) -> Optional[str]:
    if not isinstance(model_id, str):
        return None
    value = model_id.strip()
    return value or None


def get_tenant_settings(tenant_id: str) -> Dict:
    supabase = get_supabase_client()
    result = supabase.table("psychologists").select("*").eq("id", tenant_id).execute()
    if not result.data:
        return {}
    psychologist = Psychologist(**result.data[0])
    if not psychologist or not psychologist.settings:
        return {}
    return psychologist.settings.model_dump()


def _to_settings_dict(settings: Any) -> Dict:
    if settings is None:
        return {}
    if isinstance(settings, dict):
        return settings
    if hasattr(settings, "model_dump"):
        return settings.model_dump()
    if hasattr(settings, "dict"):
        return settings.dict()
    return {}


def resolve_model_for_task(
    tenant_id: str,
    task: str,
    settings: Optional[Dict] = None,
    fallback_model: Optional[str] = None,
    prompt_id: Optional[str] = None,
) -> str:
    """
    Returns model id for a task using tenant routing preferences.

    Priority:
    0) Prompt-level admin override (global)
    1) settings.ai_model_routing[task]
    2) settings.ai_model
    3) fallback_model
    4) AI_MODEL_ID env
    5) gpt-4o-mini
    """
    routing = {}
    task_key = (task or "").strip().lower()
    prompt_key = (prompt_id or "").strip()

    if prompt_key:
        ensure_prompt_definition(
            prompt_key,
            usage_hint={
                "surface": "Backend",
                "screen": "Roteamento de Modelo",
                "route": "n/a",
                "function": f"resolve_model_for_task(task={task_key or 'default'})",
                "endpoint": "model_router",
                "file": "backend/app/services/model_router.py",
                "notes": "Prompt identificado no roteamento de modelo.",
            },
        )
        forced_model = _normalize_model_id(get_prompt_model_override(prompt_key))
        if forced_model:
            return forced_model

    effective_settings = _to_settings_dict(settings) if settings is not None else get_tenant_settings(tenant_id)
    if isinstance(effective_settings.get("ai_model_routing"), dict):
        routing = effective_settings.get("ai_model_routing") or {}

    routed = _normalize_model_id(routing.get(task_key))
    if routed:
        return routed

    generic = _normalize_model_id(effective_settings.get("ai_model"))
    if generic:
        return generic

    fallback = _normalize_model_id(fallback_model)
    if fallback:
        return fallback

    env_default = _normalize_model_id(os.getenv("AI_MODEL_ID"))
    if env_default:
        return env_default

    return "gpt-4o-mini"
