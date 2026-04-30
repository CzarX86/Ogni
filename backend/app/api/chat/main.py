"""Chat Main Module

Main chat interaction endpoint with AI secretary.
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.services.auth import get_current_user, resolve_tenant_id
from app.agents.secretary import RorschSecretary
from app.services.firebase import firebase_service
from app.services.ai_execution import run_with_deadline, AIExecutionDeadlineError
from app.services.model_router import resolve_model_for_task
from ._shared import detect_crisis, _safe_excerpt

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    tenant_id: Optional[str] = None
    context: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    response: str
    actions: List[Dict[str, Any]] = Field(default_factory=list)
    crisis_detected: bool = False
    crisis_severity: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


@router.post("/")
async def chat_interaction(
    payload: ChatRequest,
    user=Depends(get_current_user),
):
    """Main chat interaction with AI secretary."""
    tenant_id = payload.tenant_id or resolve_tenant_id(user)
    
    # Check for crisis indicators
    crisis = detect_crisis(payload.message)
    
    # If crisis detected, return safety response
    if crisis["detected"] and crisis["severity"] in ["high", "medium"]:
        return ChatResponse(
            response=_get_safety_response(crisis["severity"]),
            actions=[],
            crisis_detected=True,
            crisis_severity=crisis["severity"],
            metadata={"crisis": crisis},
        )
    
    try:
        # Initialize secretary agent
        secretary = RorschSecretary(tenant_id=tenant_id, user_id=user.get("user_id"))
        
        # Get response with deadline
        result = await run_with_deadline(
            lambda: secretary.get_response(payload.message, payload.context),
            deadline_seconds=_get_timeout_for_message(payload.message),
        )
        
        return ChatResponse(
            response=result.get("response", ""),
            actions=result.get("actions", []),
            metadata={
                "tenant_id": tenant_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )
    
    except AIExecutionDeadlineError as e:
        raise HTTPException(
            status_code=504,
            detail="Request timeout. Please try again with a shorter message.",
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing chat: {str(e)}",
        )


def _get_safety_response(severity: str) -> str:
    """Get safety response for crisis situations."""
    if severity == "high":
        return """Estou muito preocupado com o que você está passando. É importante que você converse com alguém agora mesmo.

🆘 **Recursos de Emergência:**
- **CVV (Centro de Valorização da Vida)**: 188 (ligação gratuita, 24h)
- **SAMU**: 192
- **Bombeiros**: 193

Por favor, busque ajuda profissional imediatamente. Você não está sozinho(a)."""
    
    return """Entendo que você está passando por um momento difícil. É importante conversar sobre isso com um profissional.

Se estiver em crise, o CVV oferece apoio emocional: 188 (ligação gratuita, 24h).

Como posso ajudar você hoje?"""


def _get_timeout_for_message(message: str) -> int:
    """Get timeout based on message complexity."""
    word_count = len(message.split())
    if word_count <= 3:
        return 5  # Greetings, tests
    if word_count <= 7:
        return 10  # Simple questions
    if word_count <= 15:
        return 20  # Information requests
    return 30  # Complex analysis
