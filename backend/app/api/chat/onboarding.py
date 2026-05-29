"""Chat Onboarding FAQ Module

Onboarding FAQ resolution and management.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, resolve_tenant_id
from app.services.supabase import get_supabase_client
from app.services.ai_model_factory import create_ai_model
from app.services.ai_execution import run_sync_with_deadline
from ._shared import _normalize_text, _safe_excerpt

router = APIRouter(prefix="/chat/onboarding-faq", tags=["chat-onboarding"])


class OnboardingFaqResolveRequest(BaseModel):
    step: int = Field(..., ge=1, le=5)
    question: str
    context: Optional[Dict[str, Any]] = None


class OnboardingFaqItem(BaseModel):
    id: str
    step: int
    question: str
    answer: str
    aliases: List[str] = Field(default_factory=list)
    order: int
    status: str


@router.get("/")
async def get_onboarding_faq(
    step: Optional[int] = None,
    archived: bool = False,
    user=Depends(get_current_user),
):
    """Get onboarding FAQ items."""
    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    query = supabase.table("onboarding_faq").select("*").eq("archived", archived)
    if step:
        query = query.eq("step", step)

    result = query.execute()
    items = []
    for row in (result.data or []):
        row_id = row.pop("id", None)
        if row_id:
            items.append({"id": row_id, **row})

    return {"items": items}


@router.post("/resolve")
async def resolve_onboarding_faq(
    payload: OnboardingFaqResolveRequest,
    user=Depends(get_current_user),
):
    """Resolve onboarding FAQ question with AI."""
    supabase = get_supabase_client()
    tenant_id = resolve_tenant_id(user)

    # Find matching FAQ
    result = (
        supabase.table("onboarding_faq")
        .select("*")
        .eq("step", payload.step)
        .eq("status", "active")
        .execute()
    )

    best_match = None
    best_score = 0

    question_normalized = _normalize_text(payload.question)

    for row in (result.data or []):
        row_id = row.pop("id", None)
        data = row
        score = _calculate_match_score(question_normalized, data)

        if score > best_score and score >= 0.5:
            best_score = score
            best_match = {"id": row_id, **data}
    
    if best_match:
        return {
            "matched": True,
            "confidence": best_score,
            "question": best_match["question"],
            "answer": best_match["answer"],
            "faq_id": best_match["id"],
        }
    
    # No match - use AI to generate answer
    try:
        model = create_ai_model(model_id="gpt-4o-mini", provider=None, raise_on_missing_key=False)
        prompt = f"Responda esta dúvida de onboarding (passo {payload.step}): {payload.question}"
        
        response = run_sync_with_deadline(
            lambda m=model: m.generate_message([{"role": "user", "content": prompt}]),
            deadline_seconds=15,
        )
        
        return {
            "matched": False,
            "confidence": 0.0,
            "answer": response.content if response else "Desculpe, não consegui gerar uma resposta.",
            "suggestion": "Esta resposta foi gerada por IA. Considere adicionar esta pergunta ao FAQ.",
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error resolving FAQ: {str(e)}")


@router.get("/quick-replies")
async def get_quick_replies(
    step: int = Query(..., ge=1, le=5),
    user=Depends(get_current_user),
):
    """Get quick reply suggestions for onboarding step."""
    supabase = get_supabase_client()

    result = (
        supabase.table("onboarding_faq")
        .select("*")
        .eq("step", step)
        .eq("status", "active")
        .order("order")
        .limit(5)
        .execute()
    )

    suggestions = []
    for row in (result.data or []):
        row_id = row.get("id")
        suggestions.append({
            "id": row_id,
            "question": row.get("question"),
            "aliases": row.get("aliases", []),
        })

    return {"suggestions": suggestions}


def _calculate_match_score(question: str, faq_data: Dict) -> float:
    """Calculate match score between question and FAQ."""
    score = 0.0
    
    # Check question match
    faq_question = _normalize_text(faq_data.get("question", ""))
    if question in faq_question or faq_question in question:
        score += 0.5
    
    # Check aliases
    for alias in faq_data.get("aliases", []):
        alias_normalized = _normalize_text(alias)
        if alias_normalized in question or question in alias_normalized:
            score += 0.3
            break
    
    # Check answer keywords
    faq_answer = _normalize_text(faq_data.get("answer", ""))
    words = question.split()
    matching_words = sum(1 for w in words if w in faq_answer and len(w) > 3)
    score += min(0.2, matching_words * 0.05)
    
    return min(1.0, score)
