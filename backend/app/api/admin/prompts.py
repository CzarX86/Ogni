"""Admin AI Prompts Management Module

Endpoints for managing AI prompt definitions, overrides, and comparisons.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, is_owner
from app.services.firebase import firebase_service
from app.services.prompt_registry import (
    get_prompt_text,
    get_prompt_definition,
    create_prompt_definition,
    list_prompt_definitions,
    save_prompt_override,
    clear_prompt_override,
    get_prompt_override,
    render_prompt_template,
)
from app.services.ai_model_factory import create_ai_model
from app.services.ai_execution import run_sync_with_deadline
from ._shared import (
    _ensure_owner,
    _to_iso_deep,
    _coerce_datetime,
)

router = APIRouter(prefix="/admin/ai-prompts", tags=["admin-prompts"])


# ============================================================================
# Pydantic Models
# ============================================================================

class AIPromptUsageEntryPayload(BaseModel):
    """Track where prompt is used."""
    surface: Optional[str] = None
    screen: Optional[str] = None
    route: Optional[str] = None
    function: Optional[str] = None
    endpoint: Optional[str] = None
    file: Optional[str] = None
    notes: Optional[str] = None


class AIPromptDefinitionCreatePayload(BaseModel):
    """Create new prompt definition with metadata."""
    id: str = Field(..., min_length=3, max_length=120)
    name: str = Field(..., min_length=1, max_length=180)
    group: str = Field(..., min_length=1, max_length=120)
    kind: str = Field(default="template", min_length=1, max_length=24)
    description: Optional[str] = Field(default=None, max_length=500)
    sort_order: int = Field(default=9999, ge=0, le=999999)
    placeholders: List[str] = Field(default_factory=list)
    sample_context: dict = Field(default_factory=dict)
    default_template: str = Field(..., min_length=1)
    playground_default_input: Optional[str] = Field(default=None, max_length=4000)
    usage_map: List[AIPromptUsageEntryPayload] = Field(default_factory=list)


class AIPromptDefinitionUpdatePayload(BaseModel):
    """Update existing prompt definition."""
    name: Optional[str] = Field(default=None, min_length=1, max_length=180)
    group: Optional[str] = Field(default=None, min_length=1, max_length=120)
    kind: Optional[str] = Field(default=None, min_length=1, max_length=24)
    description: Optional[str] = Field(default=None, max_length=500)
    sort_order: Optional[int] = Field(default=None, ge=0, le=999999)
    placeholders: Optional[List[str]] = None
    sample_context: Optional[dict] = None
    default_template: Optional[str] = Field(default=None, min_length=1)
    playground_default_input: Optional[str] = Field(default=None, max_length=4000)
    usage_map: Optional[List[AIPromptUsageEntryPayload]] = None


class AIPromptUpdatePayload(BaseModel):
    """Update prompt template."""
    template: str = Field(..., min_length=1)
    notes: Optional[str] = None


class AIPromptComparePayload(BaseModel):
    """Compare prompt outputs across models."""
    template: str
    input_text: str
    model_ids: List[str] = Field(default_factory=lambda: ["gpt-4o-mini", "gpt-4o"])


class AIPromptModelOverridePayload(BaseModel):
    """Override model for specific prompt."""
    model_id: str


# ============================================================================
# API Endpoints
# ============================================================================

@router.get("")
async def list_prompts(
    group: Optional[str] = None,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """List all AI prompt definitions."""
    _ensure_owner(owner)
    
    definitions = list_prompt_definitions(group=group)
    return {"definitions": _to_iso_deep(definitions)}


@router.post("")
async def create_prompt(
    payload: AIPromptDefinitionCreatePayload,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Create a new AI prompt definition."""
    _ensure_owner(owner)
    
    definition = create_prompt_definition(
        prompt_id=payload.id,
        name=payload.name,
        group=payload.group,
        kind=payload.kind,
        description=payload.description,
        sort_order=payload.sort_order,
        placeholders=payload.placeholders,
        sample_context=payload.sample_context,
        default_template=payload.default_template,
        playground_default_input=payload.playground_default_input,
        usage_map=payload.usage_map,
    )
    
    return {"definition": definition}


@router.put("/{prompt_id}/definition")
async def update_prompt_definition(
    prompt_id: str,
    payload: AIPromptDefinitionUpdatePayload,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Update prompt definition."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    doc_ref = db.collection("ai_prompt_definitions").document(prompt_id)
    
    doc = doc_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Prompt definition not found")
    
    update_data = {k: v for k, v in payload.dict(exclude_unset=True).items() if v is not None}
    doc_ref.update(update_data)
    
    return {"message": "Definition updated", "prompt_id": prompt_id}


@router.get("/models")
async def list_supported_models(
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """List supported AI models for prompts."""
    _ensure_owner(owner)
    
    models = [
        {"id": "gpt-4o-mini", "name": "GPT-4o Mini", "provider": "openai", "available": True},
        {"id": "gpt-4o", "name": "GPT-4o", "provider": "openai", "available": True},
        {"id": "deepseek-chat", "name": "DeepSeek Chat", "provider": "deepseek", "available": True},
    ]
    
    return {"models": models}


@router.get("/{prompt_id}")
async def get_prompt(
    prompt_id: str,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Get prompt by ID."""
    _ensure_owner(owner)
    
    definition = get_prompt_definition(prompt_id)
    if not definition:
        raise HTTPException(status_code=404, detail="Prompt not found")
    
    return {"definition": definition}


@router.get("/{prompt_id}/preview")
async def get_prompt_preview(
    prompt_id: str,
    input_text: Optional[str] = None,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Get prompt preview with rendered template."""
    _ensure_owner(owner)
    
    try:
        text = get_prompt_text(prompt_id)
        if input_text:
            text = render_prompt_template(prompt_id, context={"input": input_text})
        
        return {"prompt_id": prompt_id, "template": text}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error rendering prompt: {str(e)}")


@router.post("/{prompt_id}/compare")
async def compare_prompt_outputs(
    prompt_id: str,
    payload: AIPromptComparePayload,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Compare prompt outputs across models."""
    _ensure_owner(owner)
    
    results = []
    
    for model_id in payload.model_ids:
        try:
            model = create_ai_model(model_id=model_id, provider=None, raise_on_missing_key=False)
            if not model:
                continue
            
            response = run_sync_with_deadline(
                lambda m=model: m.generate_message([{"role": "user", "content": payload.template}]),
                deadline_seconds=30
            )
            
            results.append({
                "model_id": model_id,
                "output": response.content if response else None,
                "success": True,
            })
        except Exception as e:
            results.append({
                "model_id": model_id,
                "error": str(e),
                "success": False,
            })
    
    return {"comparisons": results}


@router.put("/{prompt_id}")
async def update_prompt_template(
    prompt_id: str,
    payload: AIPromptUpdatePayload,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Update prompt template (create override)."""
    _ensure_owner(owner)
    
    save_prompt_override(prompt_id, payload.template, payload.notes)
    
    return {"message": "Override saved", "prompt_id": prompt_id}


@router.put("/{prompt_id}/model-override")
async def set_model_override(
    prompt_id: str,
    payload: AIPromptModelOverridePayload,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Set model override for prompt."""
    _ensure_owner(owner)
    
    db = firebase_service.db
    doc_ref = db.collection("ai_prompt_model_overrides").document(prompt_id)
    doc_ref.set({
        "prompt_id": prompt_id,
        "model_id": payload.model_id,
        "updated_at": datetime.now(timezone.utc),
    })
    
    return {"message": "Model override set", "prompt_id": prompt_id}


@router.delete("/{prompt_id}/override")
async def clear_prompt_override(
    prompt_id: str,
    user=Depends(get_current_user),
    owner: bool = Depends(is_owner),
):
    """Clear prompt override."""
    _ensure_owner(owner)
    
    clear_prompt_override(prompt_id)
    
    return {"message": "Override cleared", "prompt_id": prompt_id}
