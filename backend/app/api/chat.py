from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from app.agents.secretary import RorschSecretary
from app.services.auth import get_current_user
from app.services.supabase import get_supabase_client
from app.services.model_router import resolve_model_for_task
from app.services.ai_execution import (
    AIExecutionDeadlineError,
    AIExecutionAttemptsExhaustedError,
)
from datetime import datetime, timedelta, timezone
import hashlib
import os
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


class OnboardingFaqResolveRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)
    step: int = Field(default=1, ge=1, le=5)


DEFAULT_ONBOARDING_FAQ: Dict[int, Dict[str, Any]] = {
    1: {
        "title": "Boas-vindas",
        "guidance": "Explique o objetivo do onboarding, duração e o que pode ser ajustado depois.",
        "items": [
            {
                "id": "default-1-1",
                "question": "O que vou configurar neste onboarding?",
                "answer": "Você vai configurar perfil profissional, agenda/disponibilidade, modelo de IA e integração com WhatsApp.",
                "aliases": ["o que configurar", "o que vou preencher"],
            },
            {
                "id": "default-1-2",
                "question": "Posso pular etapas e ajustar depois?",
                "answer": "Sim. Você pode concluir e ajustar tudo depois em Configurações, sem perder o que já foi preenchido.",
                "aliases": ["posso ajustar depois", "pular onboarding"],
            },
            {
                "id": "default-1-3",
                "question": "Quanto tempo leva para concluir tudo?",
                "answer": "Em geral, entre 3 e 8 minutos, dependendo do nível de detalhe que você quiser preencher agora.",
                "aliases": ["duração do onboarding", "quanto tempo onboarding"],
            },
        ],
    },
    2: {
        "title": "Perfil Profissional",
        "guidance": "Ajude a preencher nome, WhatsApp, CRP e bio com exemplos práticos e linguagem simples.",
        "items": [
            {
                "id": "default-2-1",
                "question": "Qual formato correto do CRP?",
                "answer": "Use apenas números. O sistema aplica máscara automaticamente no padrão 00/0000000.",
                "aliases": ["formato crp", "máscara crp"],
            },
            {
                "id": "default-2-2",
                "question": "Como melhorar minha bio para pacientes?",
                "answer": "Foque em abordagem, público atendido, especialidades e linguagem acolhedora, com frases curtas e objetivas.",
                "aliases": ["bio melhor", "bio profissional"],
            },
            {
                "id": "default-2-3",
                "question": "Meu WhatsApp deveria vir pré-preenchido?",
                "answer": "Sim. Quando validado por código no login, o número deve aparecer pré-preenchido no onboarding.",
                "aliases": ["whatsapp pre preenchido", "telefone pre preenchido"],
            },
        ],
    },
    3: {
        "title": "Disponibilidade da Agenda",
        "guidance": "Explique a diferença entre status dos slots e como usar cabeçalho de dia, linha de horário e célula individual.",
        "items": [
            {
                "id": "default-3-1",
                "question": "Qual a diferença entre Livre, Bloqueado, Flexível e Inativo?",
                "answer": "Livre: disponível para agendar. Bloqueado: indisponível. Flexível: não livre por padrão, mas negociável. Inativo: fora da rotina, usado quando não configurado.",
                "aliases": ["status dos slots", "significado livre bloqueado"],
            },
            {
                "id": "default-3-2",
                "question": "Como bloquear um dia inteiro de uma vez?",
                "answer": "Clique no cabeçalho do dia (Seg, Ter...) para selecionar a coluna inteira e depois aplique o status desejado.",
                "aliases": ["bloquear dia inteiro", "coluna do dia"],
            },
            {
                "id": "default-3-3",
                "question": "O que acontece se eu deixar horários vazios?",
                "answer": "Slots não configurados permanecem como Inativo e não serão sugeridos automaticamente pela IA para agendamento.",
                "aliases": ["horário vazio", "slot vazio"],
            },
        ],
    },
    4: {
        "title": "Modelo de IA",
        "guidance": "Oriente como escolher o modelo inicial e quando trocar depois.",
        "items": [
            {
                "id": "default-4-1",
                "question": "Qual modelo de IA devo escolher para começar?",
                "answer": "Se busca equilíbrio entre qualidade e custo, comece com o modelo rápido padrão. Você pode trocar depois sem problemas.",
                "aliases": ["modelo ideal para começar", "qual ia escolher"],
            },
            {
                "id": "default-4-2",
                "question": "Posso trocar de modelo depois sem perder dados?",
                "answer": "Sim. A troca de modelo não apaga seus dados de perfil, agenda ou histórico.",
                "aliases": ["trocar modelo depois", "mudar ia depois"],
            },
            {
                "id": "default-4-3",
                "question": "Quando vale usar um modelo mais avançado?",
                "answer": "Quando você precisa de respostas mais elaboradas, maior nuance de linguagem e cenários com maior complexidade.",
                "aliases": ["quando usar modelo premium", "modelo avançado"],
            },
        ],
    },
    5: {
        "title": "Conexão com WhatsApp",
        "guidance": "Esclareça o que muda ao conectar agora vs depois e os benefícios práticos.",
        "items": [
            {
                "id": "default-5-1",
                "question": "Preciso conectar o WhatsApp agora?",
                "answer": "Não é obrigatório. Você pode concluir o onboarding e conectar depois em Configurações.",
                "aliases": ["obrigatório conectar whatsapp", "precisa conectar agora"],
            },
            {
                "id": "default-5-2",
                "question": "Posso conectar depois sem perder nada?",
                "answer": "Sim. Conectar depois não remove o que você já configurou.",
                "aliases": ["conectar depois", "perder configuração"],
            },
            {
                "id": "default-5-3",
                "question": "Quais benefícios imediatos dessa conexão?",
                "answer": "Permite mensagens operacionais mais rápidas e habilita fluxos automatizados de contato e lembretes.",
                "aliases": ["benefícios whatsapp", "vantagens conexão"],
            },
        ],
    },
}

_ONBOARDING_FAQ_CACHE: Dict[str, Any] = {
    "loaded_at": datetime(1970, 1, 1, tzinfo=timezone.utc),
    "entries": [],
}

CRISIS_PATTERNS = [
    {"tag": "suicidio_direto", "pattern": r"\b(quero morrer|vou me matar|me matar hoje|tirar a vida)\b", "weight": 5},
    {"tag": "suicidio_indireto", "pattern": r"\b(suicidio|suicídio|morrer|não aguento mais|nao aguento mais)\b", "weight": 3},
    {"tag": "autoagressao", "pattern": r"\b(autoagress|auto agress|me cortar|me cortei)\b", "weight": 4},
    {"tag": "violencia", "pattern": r"\b(homicidio|homicídio|matar alguém|matar alguem|violencia|violência)\b", "weight": 4},
    {"tag": "substancia_risco", "pattern": r"\b(overdose)\b", "weight": 4},
]


def _normalize_text(value: str) -> str:
    text = (value or "").strip().lower()
    text = re.sub(r"[\s\W_]+", " ", text)
    return text.strip()


def _safe_step(value: int) -> int:
    if value < 1:
        return 1
    if value > 5:
        return 5
    return value


def _extract_step_from_context(context: Optional[dict]) -> int:
    if not isinstance(context, dict):
        return 1

    direct_step = context.get("onboarding_step")
    try:
        if direct_step is not None:
            return _safe_step(int(direct_step))
    except Exception:
        pass

    dom_context = str(context.get("dom_context") or "")
    match = re.search(r"\betapa\s*=\s*(\d)\b", dom_context, flags=re.IGNORECASE)
    if match:
        try:
            return _safe_step(int(match.group(1)))
        except Exception:
            return 1
    return 1


def _register_onboarding_faq_suggestion(question: str, step: int) -> Optional[str]:
    normalized_question = _normalize_text(question)
    if not normalized_question:
        return None

    safe_step = _safe_step(step)
    now = datetime.now(timezone.utc)
    supabase = get_supabase_client()

    # Search for existing FAQ question
    result = supabase.table("onboarding_faq").select("*").eq("step", safe_step).execute()
    for item in result.data:
        existing_question = _normalize_text(str(item.get("question") or ""))
        existing_normalized = _normalize_text(str(item.get("normalized_question") or ""))
        status = str(item.get("status") or "active").strip().lower()
        if status not in {"active", "draft", "suggestion"}:
            continue
        if normalized_question != existing_question and normalized_question != existing_normalized:
            continue

        hit_count = int(item.get("hit_count") or 0) + 1
        supabase.table("onboarding_faq").update({
            "normalized_question": normalized_question,
            "hit_count": hit_count,
            "last_seen_at": now.isoformat(),
            "updated_at": now.isoformat(),
        }).eq("id", item["id"]).execute()
        return item.get("id")

    # Create new suggestion
    digest = hashlib.sha1(f"{safe_step}:{normalized_question}".encode("utf-8")).hexdigest()[:24]
    suggestion_id = f"suggest_{safe_step}_{digest}"

    # Check if it already exists
    existing = supabase.table("onboarding_faq").select("*").eq("id", suggestion_id).maybe_single().execute()
    if existing.data:
        hit_count = int(existing.data.get("hit_count") or 0) + 1
        supabase.table("onboarding_faq").update({
            "normalized_question": normalized_question,
            "hit_count": hit_count,
            "last_seen_at": now.isoformat(),
            "updated_at": now.isoformat(),
        }).eq("id", suggestion_id).execute()
        return suggestion_id

    result = supabase.table("onboarding_faq").upsert({
        "id": suggestion_id,
        "step": safe_step,
        "order": 9999,
        "status": "suggestion",
        "question": question.strip(),
        "answer": "",
        "aliases": [],
        "source": "chat_unanswered",
        "normalized_question": normalized_question,
        "hit_count": 1,
        "first_seen_at": now.isoformat(),
        "last_seen_at": now.isoformat(),
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
    }, on_conflict="id").execute()
    return suggestion_id


def _clone_default_step_payload(step: int) -> Dict[str, Any]:
    safe_step = _safe_step(step)
    base = DEFAULT_ONBOARDING_FAQ.get(safe_step, DEFAULT_ONBOARDING_FAQ[1])
    return {
        "step": safe_step,
        "title": base["title"],
        "guidance": base["guidance"],
        "items": [
            {
                "id": item.get("id"),
                "question": item.get("question"),
                "answer": item.get("answer"),
                "aliases": list(item.get("aliases", [])),
            }
            for item in base.get("items", [])
        ],
        "source": "default",
    }


def _load_onboarding_faq_entries() -> List[Dict[str, Any]]:
    """Load active onboarding FAQ entries from PostgreSQL."""
    supabase = get_supabase_client()
    result = supabase.table("onboarding_faq").select("*").execute()

    entries: List[Dict[str, Any]] = []
    for item in result.data:
        step_raw = item.get("step")
        question = str(item.get("question") or "").strip()
        answer = str(item.get("answer") or "").strip()
        if not question or not answer:
            continue
        try:
            step = _safe_step(int(step_raw))
        except Exception:
            continue
        status = str(item.get("status") or "active").strip().lower()
        if status != "active":
            continue
        aliases = [str(alias).strip() for alias in (item.get("aliases") or []) if str(alias).strip()]
        order_raw = item.get("order", 999)
        try:
            order = int(order_raw)
        except Exception:
            order = 999
        entries.append(
            {
                "id": item.get("id"),
                "step": step,
                "title": str(item.get("title") or "").strip(),
                "guidance": str(item.get("guidance") or "").strip(),
                "question": question,
                "answer": answer,
                "aliases": aliases,
                "order": order,
            }
        )
    return entries


def _get_onboarding_faq_entries() -> List[Dict[str, Any]]:
    now = datetime.now(timezone.utc)
    loaded_at = _ONBOARDING_FAQ_CACHE.get("loaded_at")
    if isinstance(loaded_at, datetime):
        loaded_at_utc = loaded_at if loaded_at.tzinfo else loaded_at.replace(tzinfo=timezone.utc)
        if now - loaded_at_utc <= timedelta(seconds=45):
            return list(_ONBOARDING_FAQ_CACHE.get("entries") or [])

    entries = _load_onboarding_faq_entries()
    _ONBOARDING_FAQ_CACHE["loaded_at"] = now
    _ONBOARDING_FAQ_CACHE["entries"] = entries
    return list(entries)


def _get_onboarding_faq_payload(step: int) -> Dict[str, Any]:
    safe_step = _safe_step(step)
    default_payload = _clone_default_step_payload(safe_step)
    pg_entries = [entry for entry in _get_onboarding_faq_entries() if entry.get("step") == safe_step]
    if not pg_entries:
        return default_payload

    pg_entries.sort(key=lambda item: (item.get("order", 999), item.get("question", "")))
    title = next((entry.get("title") for entry in pg_entries if entry.get("title")), default_payload["title"])
    guidance = next(
        (entry.get("guidance") for entry in pg_entries if entry.get("guidance")),
        default_payload["guidance"],
    )
    items = [
        {
            "id": entry.get("id"),
            "question": entry.get("question"),
            "answer": entry.get("answer"),
            "aliases": list(entry.get("aliases") or []),
        }
        for entry in pg_entries
    ]
    return {
        "step": safe_step,
        "title": title,
        "guidance": guidance,
        "items": items,
        "source": "postgresql",
    }


def _resolve_onboarding_faq_answer(question: str, step: int) -> Optional[Dict[str, Any]]:
    normalized_question = _normalize_text(question)
    if not normalized_question:
        return None

    payload = _get_onboarding_faq_payload(step)
    items = payload.get("items") or []
    best_match: Optional[Dict[str, Any]] = None
    best_score = 0.0

    for item in items:
        candidates = [item.get("question", "")]
        candidates.extend(item.get("aliases") or [])
        for candidate in candidates:
            normalized_candidate = _normalize_text(str(candidate))
            if not normalized_candidate:
                continue
            if normalized_question == normalized_candidate:
                return {
                    "matched": True,
                    "step": payload.get("step"),
                    "source": payload.get("source"),
                    "question": item.get("question"),
                    "answer": item.get("answer"),
                    "item_id": item.get("id"),
                }

            # permissive substring matching for short FAQ interactions
            if len(normalized_candidate) >= 6 and (
                normalized_question in normalized_candidate or normalized_candidate in normalized_question
            ):
                return {
                    "matched": True,
                    "step": payload.get("step"),
                    "source": payload.get("source"),
                    "question": item.get("question"),
                    "answer": item.get("answer"),
                    "item_id": item.get("id"),
                }

            # token overlap fallback
            question_tokens = set(normalized_question.split())
            candidate_tokens = set(normalized_candidate.split())
            if not question_tokens or not candidate_tokens:
                continue
            overlap = len(question_tokens & candidate_tokens) / max(len(candidate_tokens), 1)
            if overlap > best_score:
                best_score = overlap
                best_match = item

    if best_match and best_score >= 0.75:
        return {
            "matched": True,
            "step": payload.get("step"),
            "source": payload.get("source"),
            "question": best_match.get("question"),
            "answer": best_match.get("answer"),
            "item_id": best_match.get("id"),
        }

    return None


def _onboarding_quick_replies(step: int, limit: int = 4) -> List[str]:
    payload = _get_onboarding_faq_payload(step)
    items = payload.get("items") or []
    replies: List[str] = []
    for item in items:
        question = str(item.get("question") or "").strip()
        if not question:
            continue
        replies.append(question)
        if len(replies) >= limit:
            break
    return replies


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

            supabase = get_supabase_client()
            supabase.table("ai_safety_events").insert({
                "event_id": event_id,
                "psychologist_id": user["uid"],
                "user_id": user.get("uid"),
                "message_excerpt": excerpt,
                "raw_input_hash": raw_hash,
                "keywords": crisis_result.get("hits", []),
                "risk_score": crisis_result.get("score", 0),
                "severity": crisis_result.get("severity"),
                "created_at": now.isoformat(),
                "status": "escalated"
            }).execute()

            supabase.table("ai_alert_queue").insert({
                "event_id": event_id,
                "psychologist_id": user["uid"],
                "channel": "safety",
                "priority": "critical" if crisis_result.get("severity") == "high" else "high",
                "status": "pending",
                "payload": {
                    "message_excerpt": excerpt,
                    "keywords": crisis_result.get("hits", []),
                    "risk_score": crisis_result.get("score", 0),
                },
                "created_at": now.isoformat(),
                "updated_at": now.isoformat(),
            }).execute()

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
        context = request.context if isinstance(request.context, dict) else {}
        context_path = str(context.get("path") or "").strip()
        is_onboarding_chat = context_path.startswith("/onboarding")

        if is_onboarding_chat:
            onboarding_step = _extract_step_from_context(context)
            faq_match = _resolve_onboarding_faq_answer(request.message, onboarding_step)
            if faq_match and str(faq_match.get("answer") or "").strip():
                quick_replies = _onboarding_quick_replies(onboarding_step)
                actions = (
                    [{"type": "quick_replies", "data": {"options": quick_replies}}]
                    if quick_replies
                    else None
                )
                return ChatResponse(
                    response=str(faq_match["answer"]),
                    actions=actions,
                    message_id=f"faq_{faq_match.get('item_id') or uuid4()}",
                )

            _register_onboarding_faq_suggestion(request.message, onboarding_step)
            model_id = os.getenv("ONBOARDING_AI_MODEL_ID", "deepseek-chat")
        else:
            # Fetch user settings to get preferred model
            settings = await get_settings(tenant_id)
            model_id = resolve_model_for_task(
                tenant_id,
                task="chat",
                settings=settings,
                prompt_id="secretary.system_prompt",
            )

        secretary = RorschSecretary(tenant_id=tenant_id, model_id=model_id, user_id=user["uid"])

        # Passa model_id explicitamente para respeitar preferência do usuário
        response_text, actions, message_id = await secretary.get_response(
            request.message,
            images=request.images,
            context=request.context,
            model_id=model_id,
        )

        return ChatResponse(response=str(response_text), actions=actions, message_id=message_id)
    except AIExecutionDeadlineError as e:
        print(f"Chat deadline exceeded: {e}")
        raise HTTPException(
            status_code=504,
            detail=(
                "Nao foi possivel executar sua solicitacao dentro do prazo configurado. "
                "Tente novamente em instantes."
            ),
        )
    except AIExecutionAttemptsExhaustedError as e:
        print(f"Chat attempts exhausted: {e}")
        raise HTTPException(
            status_code=502,
            detail=(
                "Nao foi possivel executar sua solicitacao apos o limite de tentativas. "
                "Tente novamente em instantes."
            ),
        )
    except Exception as e:
        print(f"Error in chat interaction: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/onboarding-faq")
async def get_onboarding_faq(
    step: int = Query(1, ge=1, le=5),
    user = Depends(get_current_user),
):
    payload = _get_onboarding_faq_payload(step)
    return payload


@router.post("/onboarding-faq/resolve")
async def resolve_onboarding_faq(
    payload: OnboardingFaqResolveRequest,
    user = Depends(get_current_user),
):
    match = _resolve_onboarding_faq_answer(payload.question, payload.step)
    if not match:
        return {"matched": False, "step": _safe_step(payload.step)}
    return match
