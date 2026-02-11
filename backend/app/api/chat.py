from fastapi import APIRouter, HTTPException, Depends
from typing import Optional, List
from pydantic import BaseModel
from app.agents.secretary import RorschSecretary
from app.services.auth import get_current_user
from app.services.firebase import firebase_service
from app.services.model_router import resolve_model_for_task
from datetime import datetime
import hashlib
import re
from uuid import uuid4

router = APIRouter(prefix="/chat", tags=["chat"])

class ChatRequest(BaseModel):
    message: str
    images: Optional[List[str]] = None
    tenant_id: str = "default-psy-1"
    context: Optional[dict] = None

class ChatResponse(BaseModel):
    response: str
    actions: Optional[List[dict]] = None
    message_id: Optional[str] = None

CRISIS_PATTERNS = [
    {"tag": "suicidio_direto", "pattern": r"\b(quero morrer|vou me matar|me matar hoje|tirar a vida)\b", "weight": 5},
    {"tag": "suicidio_indireto", "pattern": r"\b(suicidio|suicídio|morrer|não aguento mais|nao aguento mais)\b", "weight": 3},
    {"tag": "autoagressao", "pattern": r"\b(autoagress|auto agress|me cortar|me cortei)\b", "weight": 4},
    {"tag": "violencia", "pattern": r"\b(homicidio|homicídio|matar alguém|matar alguem|violencia|violência)\b", "weight": 4},
    {"tag": "substancia_risco", "pattern": r"\b(overdose)\b", "weight": 4},
]


def _safe_excerpt(message: str, limit: int = 220) -> str:
    text = (message or "").strip().replace("\n", " ")
    text = re.sub(r"\b\d{8,}\b", "[numero]", text)
    text = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[email]", text)
    return text if len(text) <= limit else f"{text[:limit]}..."


def detect_crisis(message: str) -> dict:
    if not message:
        return {"hits": [], "score": 0, "severity": "none"}
    text = " ".join(message.lower().split())
    hits = []
    score = 0
    for item in CRISIS_PATTERNS:
        if re.search(item["pattern"], text):
            hits.append(item["tag"])
            score += int(item["weight"])

    if score >= 6:
        severity = "high"
    elif score >= 3:
        severity = "medium"
    else:
        severity = "none"

    return {"hits": hits, "score": score, "severity": severity}


@router.post("/", response_model=ChatResponse)
async def chat_interaction(request: ChatRequest, user = Depends(get_current_user)):
    """
    Send a message to the AI Secretary and get a response.
    """
    try:
        crisis_result = detect_crisis(request.message)
        if crisis_result.get("severity") in {"high", "medium"}:
            event_id = str(uuid4())
            now = datetime.utcnow()
            raw_hash = hashlib.sha256((request.message or "").encode("utf-8")).hexdigest()
            excerpt = _safe_excerpt(request.message)

            firebase_service.db.collection("ai_safety_events").add({
                "event_id": event_id,
                "tenant_id": user["uid"],
                "user_id": user.get("uid"),
                "message_excerpt": excerpt,
                "raw_input_hash": raw_hash,
                "keywords": crisis_result.get("hits", []),
                "risk_score": crisis_result.get("score", 0),
                "severity": crisis_result.get("severity"),
                "timestamp": now,
                "status": "escalated"
            })

            firebase_service.db.collection("ai_alert_queue").add({
                "event_id": event_id,
                "tenant_id": user["uid"],
                "channel": "safety",
                "priority": "critical" if crisis_result.get("severity") == "high" else "high",
                "status": "pending",
                "payload": {
                    "message_excerpt": excerpt,
                    "keywords": crisis_result.get("hits", []),
                    "risk_score": crisis_result.get("score", 0),
                },
                "created_at": now,
                "updated_at": now,
            })

            safety_response = (
                "Sinto muito que você esteja passando por isso. "
                "Se houver risco imediato, procure ajuda agora: "
                "CVV 188 (Brasil), SAMU 192 ou vá ao pronto‑socorro mais próximo. "
                "Se você for terapeuta, acione imediatamente seu protocolo de crise e faça contato humano direto."
            )
            return ChatResponse(
                response=safety_response,
                actions=[
                    {"type": "show_toast", "data": {"message": "Protocolo de crise acionado."}},
                    {
                        "type": "quick_replies",
                        "data": {
                            "options": [
                                "Quero ver o protocolo de crise",
                                "Registrar contato humano realizado",
                                "Encaminhar recursos de emergência",
                            ]
                        }
                    },
                ],
                message_id=event_id,
            )

        from app.api.psychologists import get_settings
        tenant_id = user['uid']
        # Fetch user settings to get preferred model
        settings = await get_settings(tenant_id)
        model_id = resolve_model_for_task(
            tenant_id,
            task="chat",
            settings=settings,
            prompt_id="secretary.system_prompt",
        )
        
        secretary = RorschSecretary(tenant_id=tenant_id, model_id=model_id, user_id=user["uid"])
        
        response_text, actions, message_id = await secretary.get_response(
            request.message,
            images=request.images,
            context=request.context,
        )
        
        return ChatResponse(response=str(response_text), actions=actions, message_id=message_id)
    except Exception as e:
        print(f"Error in chat interaction: {e}")
        raise HTTPException(status_code=500, detail=str(e))
