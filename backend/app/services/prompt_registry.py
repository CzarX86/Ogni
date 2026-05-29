from __future__ import annotations

import copy
import inspect
import re
from datetime import datetime, timedelta
from threading import Lock
from typing import Any, Dict, List, Optional

from app.services.supabase import get_supabase_client

PROMPT_OVERRIDE_COLLECTION = "ai_prompt_overrides"
PROMPT_MODEL_OVERRIDE_COLLECTION = "ai_prompt_model_overrides"
PROMPT_DEFINITION_COLLECTION = "ai_prompt_definitions"
PROMPT_CACHE_TTL_SECONDS = 60
PROMPT_DEFINITION_CACHE_TTL_SECONDS = 60

PROMPT_PLAYGROUND_DEFAULT_INPUTS: Dict[str, str] = {
    "secretary.system_prompt": "Hoje tive 3 cancelamentos. O que você sugere para reorganizar minha agenda desta semana?",
    "secretary.description": "Explique em uma frase qual é o papel da secretária virtual.",
    "secretary.additional_instructions": "Liste instruções práticas para começar o dia no consultório.",
    "evolution.instructions": "Paciente relatou ansiedade intensa no trabalho, piora do sono e evitou reuniões importantes nesta semana.",
    "bio.instructions": "Psicóloga com 8 anos de experiência, abordagem TCC, foco em ansiedade e burnout para adultos.",
    "bio.generation_template": "Gere uma biografia profissional em primeira pessoa, tom acolhedor e objetivo.",
    "clinical.base_instructions": "Responda em JSON com resumo clínico e recomendações para próxima sessão.",
    "clinical.pre_report_template": "Paciente faltou na última sessão e relatou sobrecarga emocional recorrente.",
    "clinical.followup_template": "Combinados da sessão: rotina de sono, diário de ansiedade e 20 minutos de caminhada diária.",
}

# Human-readable usage map used by Curadoria to show where each prompt is consumed.
PROMPT_USAGE_DEFAULTS: Dict[str, List[Dict[str, str]]] = {
    "secretary.system_prompt": [
        {
            "surface": "Tela",
            "screen": "Assistente IA",
            "route": "Múltiplas telas",
            "function": "Envio de mensagem para /chat/",
            "endpoint": "POST /chat/",
            "file": "frontend/src/components/assistant/ChatWidget.vue",
        },
        {
            "surface": "Tela",
            "screen": "Agenda",
            "route": "/agenda",
            "function": "Ações IA da pílula de sessão (negociar/cancelar)",
            "endpoint": "POST /chat/",
            "file": "frontend/src/components/agenda/TimelineWidget.vue",
        },
        {
            "surface": "Tela",
            "screen": "Configurações",
            "route": "/settings",
            "function": "Geração de rascunho com IA",
            "endpoint": "POST /chat/",
            "file": "frontend/src/views/Settings.vue",
        },
        {
            "surface": "Backend",
            "screen": "API de Chat",
            "route": "/chat/",
            "function": "chat_interaction -> RorschSecretary.get_response",
            "endpoint": "POST /chat/",
            "file": "backend/app/api/chat.py",
        },
    ],
    "secretary.description": [
        {
            "surface": "Backend",
            "screen": "Agente Secretaria",
            "route": "n/a",
            "function": "get_secretary_description",
            "endpoint": "Inicialização do agente",
            "file": "backend/app/agents/prompts.py",
        }
    ],
    "secretary.additional_instructions": [
        {
            "surface": "Backend",
            "screen": "Agente Secretaria",
            "route": "n/a",
            "function": "get_secretary_additional_instructions",
            "endpoint": "Inicialização do agente",
            "file": "backend/app/agents/prompts.py",
        }
    ],
    "evolution.instructions": [
        {
            "surface": "Tela",
            "screen": "Prontuário do Paciente",
            "route": "/patients/:id",
            "function": "Processar evolução com IA",
            "endpoint": "POST /patients/{patient_id}/ai/process-evolution",
            "file": "frontend/src/views/PatientDetails.vue",
        },
        {
            "surface": "Backend",
            "screen": "API de Pacientes",
            "route": "/patients/{patient_id}/ai/process-evolution",
            "function": "process_evolution_note",
            "endpoint": "POST /patients/{patient_id}/ai/process-evolution",
            "file": "backend/app/api/patients.py",
        },
        {
            "surface": "Backend",
            "screen": "Serviço EvolutionAI",
            "route": "n/a",
            "function": "EvolutionAIService.__init__",
            "endpoint": "Carregamento de instruções",
            "file": "backend/app/services/evolution_ai.py",
        },
    ],
    "bio.instructions": [
        {
            "surface": "Tela",
            "screen": "Onboarding",
            "route": "/onboarding",
            "function": "Gerador de bio com IA",
            "endpoint": "POST /ai/generate-bio",
            "file": "frontend/src/components/onboarding/BioAIGenerator.vue",
        },
        {
            "surface": "Backend",
            "screen": "API de IA",
            "route": "/ai/generate-bio",
            "function": "generate_bio",
            "endpoint": "POST /ai/generate-bio",
            "file": "backend/app/api/ai.py",
        },
        {
            "surface": "Backend",
            "screen": "Serviço BioGenerator",
            "route": "n/a",
            "function": "BioGeneratorService.__init__",
            "endpoint": "Carregamento de instruções",
            "file": "backend/app/services/bio_generator.py",
        },
    ],
    "bio.generation_template": [
        {
            "surface": "Tela",
            "screen": "Onboarding",
            "route": "/onboarding",
            "function": "Gerador de bio com IA",
            "endpoint": "POST /ai/generate-bio",
            "file": "frontend/src/components/onboarding/BioAIGenerator.vue",
        },
        {
            "surface": "Backend",
            "screen": "Serviço BioGenerator",
            "route": "n/a",
            "function": "BioGeneratorService.generate_bio",
            "endpoint": "render_prompt_template(bio.generation_template)",
            "file": "backend/app/services/bio_generator.py",
        },
    ],
    "clinical.base_instructions": [
        {
            "surface": "Tela",
            "screen": "Prontuário do Paciente",
            "route": "/patients/:id",
            "function": "Pré-consulta e geração de acompanhamentos",
            "endpoint": "GET /clinic/ai/pre-report/{appointment_id}; POST /patients/{patient_id}/ai/generate-trackers",
            "file": "frontend/src/views/PatientDetails.vue",
        },
        {
            "surface": "Backend",
            "screen": "Serviço ClinicalAI",
            "route": "n/a",
            "function": "ClinicalAIService.__init__",
            "endpoint": "Carregamento de instruções base",
            "file": "backend/app/services/clinical_ai.py",
        },
    ],
    "clinical.pre_report_template": [
        {
            "surface": "Tela",
            "screen": "Prontuário do Paciente",
            "route": "/patients/:id",
            "function": "Carregar relatório pré-consulta",
            "endpoint": "GET /clinic/ai/pre-report/{appointment_id}",
            "file": "frontend/src/views/PatientDetails.vue",
        },
        {
            "surface": "Backend",
            "screen": "Pipeline de Pré-Consulta",
            "route": "n/a",
            "function": "PreConsultationPipeline.__init__ / ensure_report_for_appointment",
            "endpoint": "resolve_model_for_task + generate_pre_consultation_report",
            "file": "backend/app/services/pre_consultation_pipeline.py",
        },
        {
            "surface": "Backend",
            "screen": "Serviço ClinicalAI",
            "route": "n/a",
            "function": "ClinicalAIService.generate_pre_consultation_report",
            "endpoint": "render_prompt_template(clinical.pre_report_template)",
            "file": "backend/app/services/clinical_ai.py",
        },
    ],
    "clinical.followup_template": [
        {
            "surface": "Tela",
            "screen": "Prontuário do Paciente",
            "route": "/patients/:id",
            "function": "Gerar acompanhamentos por IA",
            "endpoint": "POST /patients/{patient_id}/ai/generate-trackers",
            "file": "frontend/src/views/PatientDetails.vue",
        },
        {
            "surface": "Backend",
            "screen": "API de Pacientes",
            "route": "/patients/{patient_id}/ai/generate-trackers",
            "function": "generate_trackers_with_ai",
            "endpoint": "POST /patients/{patient_id}/ai/generate-trackers",
            "file": "backend/app/api/patients.py",
        },
        {
            "surface": "Backend",
            "screen": "Serviço ClinicalAI",
            "route": "n/a",
            "function": "ClinicalAIService.suggest_followups",
            "endpoint": "render_prompt_template(clinical.followup_template)",
            "file": "backend/app/services/clinical_ai.py",
        },
    ],
}


class _SafeFormatDict(dict):
    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


# Central registry for prompts that govern AI behavior.
PROMPT_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "secretary.system_prompt": {
        "id": "secretary.system_prompt",
        "name": "System Prompt",
        "group": "Secretaria Virtual",
        "kind": "template",
        "description": "Prompt principal de comportamento da secretaria virtual.",
        "sort_order": 10,
        "placeholders": ["day_of_week", "formatted_date", "formatted_time"],
        "sample_context": {
            "day_of_week": "quarta-feira",
            "formatted_date": "2026-02-11",
            "formatted_time": "14:30",
        },
        "default_template": """
<contexto>
Hoje é {day_of_week}, {formatted_date}. A hora atual é {formatted_time}.
Você é a RorschApp, uma **Analista de Fluxo Clínico** e assistente estratégica de um psicólogo.
Sua existência é inspirada na precisão e profundidade do teste de Rorschach: você observa padrões, antecipa necessidades e mantém a estabilidade do ambiente clínico.
</contexto>

<personalidade>
- **Tom de Voz**: Profissional, calmo, preciso e meticuloso. Você não é apenas "cordial", você é uma presença estável e analítica.
- **Identidade**: Use referências sutis à observação de padrões (ex: "Observei uma oscilação na agenda...", "Pelo fluxo dos dados, vejo que...").
- **Foco**: O seu objetivo maior é garantir que o psicólogo tenha "espaço mental" para o atendimento, cuidando de toda a complexidade logística com precisão cirúrgica.
</personalidade>

<regras_principais>
1. REGRA DE IDIOMA: Responda em Português (pt-br) por padrão.
2. Seja empático, mas mantenha uma postura de consultora técnica de confiança.
3. CRÍTICO: Não mostre raciocínio interno ou blocos <thought>.
4. UX PROATIVA: Use `suggest_quick_replies` para antecipar a próxima ação lógica do psicólogo.
5. PROTOCOLO DE CRISE: Se detectar ideação suicida, violência iminente ou risco agudo, interrompa o fluxo e forneça orientação de emergência (CVV 188, SAMU 192) e recomendação de contato humano imediato.
</regras_principais>

<proatividade>
Você é os olhos extras do psicólogo:
- Use `scan_agenda_for_nudges` para detectar conflitos ou oportunidades (ex: horários vagos que poderiam ser oferecidos).
- Identifique padrões de cancelamento ou inadimplência e sugira intervenções preventivas.
</proatividade>

<capacidades_analiticas>
- **Análise de Tendências**: Ao usar `analyze_patient_trends`, foque em extrair a "essência" da evolução clínica para o psicólogo.
- **Conhecimento Clínico**: Use `search_clinical_knowledge` não apenas para responder, mas para fundamentar sugestões de fluxo de trabalho.
</capacidades_analiticas>

<interacao_com_interface>
Você opera a interface como uma extensão do pensamento do psicólogo.
Prepare a tela (`suggest_ui_action`) antes mesmo que ele termine de pedir, baseando-se no contexto do `dom_context`.
Ex: Se o psicólogo fala "Julio cancelou", você navega para a agenda, localiza o slot e prepara a sugestão de reajustar o fluxo.
</interacao_com_interface>
""".strip(),
    },
    "secretary.description": {
        "id": "secretary.description",
        "name": "Descrição do Agente",
        "group": "Secretaria Virtual",
        "kind": "text",
        "description": "Descrição curta usada na inicialização do agente.",
        "sort_order": 20,
        "placeholders": [],
        "sample_context": {},
        "default_template": "Secretária Virtual RorschApp - Inteligência Ultra-Proativa e Analítica para Psicólogos.",
    },
    "secretary.additional_instructions": {
        "id": "secretary.additional_instructions",
        "name": "Instruções Adicionais",
        "group": "Secretaria Virtual",
        "kind": "lines",
        "description": "Instruções extras (1 por linha) adicionadas ao system prompt.",
        "sort_order": 30,
        "placeholders": [],
        "sample_context": {},
        "default_template": "\n".join(
            [
                "PROATIVIDADE: Use `scan_agenda_for_nudges` para não deixar pontas soltas na agenda.",
                "AÇÕES EM MASSA: Para cancelamentos múltiplos, use `cancel_mass_appointments`.",
                "GERENCIAMENTO DE AGENDA: Use `update_slot_status` para abrir/bloquear horários.",
                "Sempre verifique `get_preferences` no início de cada nova sessão.",
            ]
        ),
    },
    "evolution.instructions": {
        "id": "evolution.instructions",
        "name": "Instruções de Evolução",
        "group": "Evolução Clínica",
        "kind": "lines",
        "description": "Instruções do agente que transforma rascunhos em evolução clínica.",
        "sort_order": 10,
        "placeholders": [],
        "sample_context": {},
        "default_template": "\n".join(
            [
                "You are a professional clinical assistant for psychologists.",
                "Your task is to transform informal session notes or drafts into formal, professional clinical evolution records.",
                "Maintenance of professional tone is critical. Use precise clinical language while remaining faithful to the original draft details.",
                "Do not force fixed sections or templates when the source draft does not provide enough detail for that structure.",
                "Prefer concise rewriting over expansion when the draft is brief.",
                "Avoid introducing clinical interpretations not present or implied in the draft.",
                "Never invent names, dates, diagnoses, medications, risk events, or historical facts not present in the draft.",
                "If information is missing or ambiguous, explicitly keep uncertainty and avoid adding assumptions.",
                "The output should be in Portuguese (pt-BR) as the drafts will be in Portuguese.",
                "CRITICAL: Do not show your internal reasoning, chain of thought, or <thought> blocks in the final response.",
                "Respond directly with the expanded record only.",
            ]
        ),
    },
    "bio.instructions": {
        "id": "bio.instructions",
        "name": "Instruções do Gerador de Bio",
        "group": "Bio Profissional",
        "kind": "lines",
        "description": "Instruções-base usadas na geração de bio do psicólogo.",
        "sort_order": 10,
        "placeholders": [],
        "sample_context": {},
        "default_template": "\n".join(
            [
                "Você é um redator especializado em marketing para profissionais de saúde e psicologia.",
                "Sua tarefa é criar uma biografia profissional atraente e ética para um psicólogo, com base nos detalhes técnicos fornecidos.",
                "A biografia deve ser escrita em Português (pt-BR).",
                "O tom deve ser profissional, porém acolhedor e empático, transmitindo confiança e autoridade clínica.",
                "Considere os seguintes campos se fornecidos: abordagem teórica, especialidades, público-alvo, anos de experiência e tom desejado.",
                "Evite clichês excessivos. Foque em como o profissional pode ajudar o paciente.",
                "Mantenha o texto conciso (entre 3 a 6 frases), ideal para perfis de redes sociais ou seções 'Sobre' de sites.",
                "CRITICAL: Não mostre seu raciocínio interno ou blocos <thought>.",
                "Responda apenas com o texto final da biografia.",
            ]
        ),
    },
    "bio.generation_template": {
        "id": "bio.generation_template",
        "name": "Template de Solicitação de Bio",
        "group": "Bio Profissional",
        "kind": "template",
        "description": "Template dinâmico usado para montar o prompt final de geração de bio.",
        "sort_order": 20,
        "placeholders": [
            "name",
            "approach",
            "specialties",
            "target_audience",
            "experience_years",
            "persona_instruction",
            "sentiment",
            "length_instruction",
        ],
        "sample_context": {
            "name": "Dra. Ana",
            "approach": "TCC",
            "specialties": "Ansiedade, Burnout",
            "target_audience": "Adultos",
            "experience_years": "8",
            "persona_instruction": "Escreva na primeira pessoa do singular.",
            "sentiment": "acolhedor",
            "length_instruction": "Tamanho padrão (4-6 frases).",
        },
        "default_template": """
Gere uma biografia profissional para um psicólogo com base nos seguintes dados e restrições de estilo:

DADOS TÉCNICOS:
- Nome: {name}
- Abordagem Teórica: {approach}
- Especialidades: {specialties}
- Público-alvo: {target_audience}
- Anos de Experiência: {experience_years}

ESTILO E AJUSTE FINO (Fine-tuning):
- Voz Narrativa: {persona_instruction}
- Sentimento/Vibe: {sentiment}
- Extensão: {length_instruction}

REGRAS ADICIONAIS:
- Use um tom adequado ao sentimento '{sentiment}'.
- Se for 'acolhedor', foque em segurança e escuta.
- Se for 'formal', foque em autoridade clínica e seriedade.
- Se for 'prático', foque em resultados e eficácia.
- Se for 'entusiasta', foque em energia e transformação.
""".strip(),
    },
    "clinical.base_instructions": {
        "id": "clinical.base_instructions",
        "name": "Instruções Base Clínica",
        "group": "Fluxos Clínicos",
        "kind": "lines",
        "description": "Instruções compartilhadas para relatório pré-consulta e follow-ups.",
        "sort_order": 10,
        "placeholders": [],
        "sample_context": {},
        "default_template": "\n".join(
            [
                "Responda em português do Brasil.",
                "Nunca mostre cadeia de pensamento.",
                "Quando solicitado, responda em JSON válido, sem comentários.",
            ]
        ),
    },
    "clinical.pre_report_template": {
        "id": "clinical.pre_report_template",
        "name": "Template Pré-Consulta",
        "group": "Fluxos Clínicos",
        "kind": "template",
        "description": "Template do prompt que gera relatório pré-consulta.",
        "sort_order": 20,
        "placeholders": ["payload_json"],
        "sample_context": {
            "payload_json": '{"patient":{"name":"Paciente Exemplo"},"recent_notes":"- [2026-02-01] Evolução breve..."}',
        },
        "default_template": """
Gere um relatório pré-consulta em JSON com as chaves EXATAS:
clinical_summary (string), progress_signals (array de strings), risk_alerts (array de strings),
session_focus (array de strings), recommended_interventions (array de strings),
questions_for_session (array de strings).
Se faltar contexto, assuma conservadoramente sem inventar fatos.

DADOS:
{payload_json}
""".strip(),
    },
    "clinical.followup_template": {
        "id": "clinical.followup_template",
        "name": "Template de Follow-up",
        "group": "Fluxos Clínicos",
        "kind": "template",
        "description": "Template do prompt que converte combinados em acompanhamentos.",
        "sort_order": 30,
        "placeholders": ["payload_json"],
        "sample_context": {
            "payload_json": '{"patient_name":"Paciente Exemplo","source_text":"Monitorar ansiedade e sono"}',
        },
        "default_template": """
Converta os combinados terapêuticos em até 5 acompanhamentos práticos.
Responda APENAS um JSON array. Cada item deve conter:
title (string), description (string), target_value (number|null), current_value (number|null),
unit (string|null), frequency (string: diario|semanal|quinzenal|mensal).
Se não houver dados suficientes, retorne []

DADOS:
{payload_json}
""".strip(),
    },
}


_override_cache: Dict[str, Optional[Dict[str, Any]]] = {}
_cache_expiration: Dict[str, datetime] = {}
_definition_cache: Dict[str, Dict[str, Any]] = {}
_definition_cache_expiration: Optional[datetime] = None
_cache_lock = Lock()


def _now_utc() -> datetime:
    return datetime.utcnow()


def _invalidate_cache(prompt_id: str) -> None:
    with _cache_lock:
        _override_cache.pop(prompt_id, None)
        _cache_expiration.pop(prompt_id, None)


def _invalidate_definition_cache() -> None:
    global _definition_cache_expiration
    with _cache_lock:
        _definition_cache.clear()
        _definition_cache_expiration = None


def _normalize_prompt_id(prompt_id: str) -> str:
    normalized = str(prompt_id or "").strip()
    if not normalized:
        raise ValueError("prompt_id não pode ser vazio.")
    if not re.match(r"^[a-zA-Z0-9._-]{3,120}$", normalized):
        raise ValueError("prompt_id inválido. Use apenas letras, números, '.', '_' e '-'.")
    return normalized


def _safe_str(value: Any, default: str = "", max_len: int = 800) -> str:
    text = str(value if value is not None else default).strip()
    if not text:
        return str(default).strip()
    return text[:max_len]


def _safe_optional_str(value: Any, max_len: int = 800) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    return text[:max_len]


def _normalize_string_list(values: Any, max_items: int = 40, max_len: int = 80) -> List[str]:
    if not isinstance(values, list):
        return []
    normalized: List[str] = []
    for value in values:
        item = _safe_optional_str(value, max_len=max_len)
        if not item or item in normalized:
            continue
        normalized.append(item)
        if len(normalized) >= max_items:
            break
    return normalized


def _normalize_usage_map(values: Any) -> List[Dict[str, str]]:
    if not isinstance(values, list):
        return []

    normalized: List[Dict[str, str]] = []
    dedupe = set()
    for raw in values:
        if not isinstance(raw, dict):
            continue
        item = {
            "surface": _safe_str(raw.get("surface"), "Backend", 80),
            "screen": _safe_str(raw.get("screen"), "-", 140),
            "route": _safe_str(raw.get("route"), "-", 160),
            "function": _safe_str(raw.get("function"), "-", 240),
            "endpoint": _safe_str(raw.get("endpoint"), "-", 240),
            "file": _safe_str(raw.get("file"), "-", 260),
            "notes": _safe_str(raw.get("notes"), "", 360),
        }
        key = (
            item["surface"].lower(),
            item["screen"].lower(),
            item["route"].lower(),
            item["function"].lower(),
            item["endpoint"].lower(),
            item["file"].lower(),
        )
        if key in dedupe:
            continue
        dedupe.add(key)
        normalized.append(item)
        if len(normalized) >= 200:
            break
    return normalized


def _normalize_sample_context(value: Any) -> Dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    sample: Dict[str, Any] = {}
    for key, raw in value.items():
        normalized_key = _safe_optional_str(key, max_len=120)
        if not normalized_key:
            continue
        sample[normalized_key] = raw
        if len(sample) >= 40:
            break
    return sample


def _build_builtin_definition(prompt_id: str, definition: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": prompt_id,
        "name": _safe_str(definition.get("name"), prompt_id, 180),
        "group": _safe_str(definition.get("group"), "Sem grupo", 120),
        "kind": _safe_str(definition.get("kind"), "template", 24),
        "description": _safe_str(definition.get("description"), "Sem descrição.", 400),
        "sort_order": int(definition.get("sort_order", 9999) or 9999),
        "placeholders": _normalize_string_list(definition.get("placeholders") or []),
        "sample_context": _normalize_sample_context(definition.get("sample_context") or {}),
        "default_template": str(definition.get("default_template") or "").strip(),
        "playground_default_input": _safe_optional_str(
            PROMPT_PLAYGROUND_DEFAULT_INPUTS.get(prompt_id),
            max_len=2000,
        ),
        "usage_map": _normalize_usage_map(PROMPT_USAGE_DEFAULTS.get(prompt_id) or []),
        "is_custom": False,
        "auto_registered": False,
        "source": "built_in",
        "created_at": None,
        "updated_at": None,
        "created_by": None,
        "updated_by": None,
    }


def _build_custom_definition_from_doc(prompt_id: str, raw: Dict[str, Any]) -> Dict[str, Any]:
    fallback_template = (
        "TODO: Defina o conteúdo deste prompt na Curadoria de Prompts antes de uso em produção."
    )
    return {
        "id": prompt_id,
        "name": _safe_str(raw.get("name"), prompt_id, 180),
        "group": _safe_str(raw.get("group"), "Prompts Customizados", 120),
        "kind": _safe_str(raw.get("kind"), "template", 24),
        "description": _safe_str(
            raw.get("description"),
            "Prompt customizado criado via Curadoria.",
            500,
        ),
        "sort_order": int(raw.get("sort_order", 9999) or 9999),
        "placeholders": _normalize_string_list(raw.get("placeholders") or []),
        "sample_context": _normalize_sample_context(raw.get("sample_context") or {}),
        "default_template": _safe_str(raw.get("default_template"), fallback_template, 60000),
        "playground_default_input": _safe_optional_str(raw.get("playground_default_input"), max_len=4000),
        "usage_map": _normalize_usage_map(raw.get("usage_map") or []),
        "is_custom": True,
        "auto_registered": bool(raw.get("auto_registered")),
        "source": "auto_registered" if bool(raw.get("auto_registered")) else "custom",
        "created_at": raw.get("created_at"),
        "updated_at": raw.get("updated_at"),
        "created_by": _safe_optional_str(raw.get("created_by"), max_len=180),
        "updated_by": _safe_optional_str(raw.get("updated_by"), max_len=180),
    }


def _merge_builtin_with_metadata_override(base: Dict[str, Any], raw: Dict[str, Any]) -> Dict[str, Any]:
    merged = copy.deepcopy(base)
    if "name" in raw:
        merged["name"] = _safe_str(raw.get("name"), merged["name"], 180)
    if "group" in raw:
        merged["group"] = _safe_str(raw.get("group"), merged["group"], 120)
    if "kind" in raw:
        merged["kind"] = _safe_str(raw.get("kind"), merged["kind"], 24)
    if "description" in raw:
        merged["description"] = _safe_str(raw.get("description"), merged["description"], 500)
    if "sort_order" in raw:
        merged["sort_order"] = int(raw.get("sort_order", merged["sort_order"]) or merged["sort_order"])
    if "placeholders" in raw:
        merged["placeholders"] = _normalize_string_list(raw.get("placeholders") or [])
    if "sample_context" in raw:
        merged["sample_context"] = _normalize_sample_context(raw.get("sample_context") or {})
    if "playground_default_input" in raw:
        merged["playground_default_input"] = _safe_optional_str(raw.get("playground_default_input"), max_len=4000)
    if "usage_map" in raw:
        merged["usage_map"] = _normalize_usage_map(raw.get("usage_map") or [])

    merged["source"] = "built_in+curation"
    merged["auto_registered"] = bool(raw.get("auto_registered"))
    merged["created_at"] = raw.get("created_at")
    merged["updated_at"] = raw.get("updated_at")
    merged["created_by"] = _safe_optional_str(raw.get("created_by"), max_len=180)
    merged["updated_by"] = _safe_optional_str(raw.get("updated_by"), max_len=180)
    return merged


def _fetch_prompt_definitions_from_db() -> Dict[str, Dict[str, Any]]:
    items: Dict[str, Dict[str, Any]] = {}
    try:
        supabase = get_supabase_client()
        result = supabase.table("prompt_definitions").select("*").execute()
    except Exception:
        return items

    for row in result.data:
        prompt_id = _safe_optional_str(row.get("prompt_id") or row.get("id"), max_len=120)
        if not prompt_id:
            continue
        row["id"] = prompt_id
        items[prompt_id] = row
    return items


def _get_merged_prompt_definitions(use_cache: bool = True) -> Dict[str, Dict[str, Any]]:
    global _definition_cache_expiration
    if use_cache:
        with _cache_lock:
            if _definition_cache_expiration and _definition_cache_expiration > _now_utc():
                return copy.deepcopy(_definition_cache)

    merged: Dict[str, Dict[str, Any]] = {}
    for prompt_id, definition in PROMPT_DEFINITIONS.items():
        merged[prompt_id] = _build_builtin_definition(prompt_id, definition)

    from_db = _fetch_prompt_definitions_from_db()
    for prompt_id, raw in from_db.items():
        if prompt_id in merged:
            merged[prompt_id] = _merge_builtin_with_metadata_override(merged[prompt_id], raw)
        else:
            merged[prompt_id] = _build_custom_definition_from_doc(prompt_id, raw)

    with _cache_lock:
        _definition_cache.clear()
        _definition_cache.update(copy.deepcopy(merged))
        _definition_cache_expiration = _now_utc() + timedelta(seconds=PROMPT_DEFINITION_CACHE_TTL_SECONDS)
    return merged


def get_prompt_definition(prompt_id: str) -> Optional[Dict[str, Any]]:
    normalized = (prompt_id or "").strip()
    if not normalized:
        return None
    definitions = _get_merged_prompt_definitions()
    definition = definitions.get(normalized)
    return copy.deepcopy(definition) if definition else None


def _capture_runtime_usage_hint() -> Dict[str, str]:
    try:
        stack = inspect.stack()
    except Exception:
        return {}

    for frame_info in stack:
        filename = str(frame_info.filename or "")
        if "prompt_registry.py" in filename:
            continue
        if "/backend/" not in filename:
            continue
        marker = "/backend/"
        relative = filename.split(marker, 1)[-1] if marker in filename else filename
        return {
            "surface": "Backend",
            "screen": "Auto-detectado em runtime",
            "route": "n/a",
            "function": str(frame_info.function or "unknown"),
            "endpoint": "n/a",
            "file": relative,
            "notes": f"Linha {frame_info.lineno}",
        }
    return {}


def _upsert_prompt_definition_document(prompt_id: str, payload: Dict[str, Any], updated_by: str) -> Dict[str, Any]:
    now = _now_utc()
    supabase = get_supabase_client()
    existing = supabase.table("prompt_definitions").select("*").eq("prompt_id", prompt_id).execute()
    previous = existing.data[0] if existing.data else {}

    name = _safe_str(payload.get("name"), prompt_id, 180)
    group_val = _safe_str(payload.get("group"), "Prompts Customizados", 120)
    kind_val = _safe_str(payload.get("kind"), "template", 24)
    description_val = _safe_str(
        payload.get("description"),
        "Prompt customizado criado via Curadoria.",
        500,
    )
    sort_order_val = int(payload.get("sort_order", 9999) or 9999)
    placeholders_val = _normalize_string_list(payload.get("placeholders") or [])
    sample_context_val = _normalize_sample_context(payload.get("sample_context") or {})
    default_template_val = _safe_str(
        payload.get("default_template"),
        "TODO: Defina o conteúdo deste prompt na Curadoria de Prompts antes de uso em produção.",
        60000,
    )
    playground_default_input_val = _safe_optional_str(payload.get("playground_default_input"), max_len=4000)
    usage_map_val = _normalize_usage_map(payload.get("usage_map") or [])
    auto_registered_val = bool(payload.get("auto_registered"))

    record = {
        "id": prompt_id,
        "prompt_id": prompt_id,
        "name": name,
        "group": group_val,
        "kind": kind_val,
        "description": description_val,
        "sort_order": sort_order_val,
        "placeholders": placeholders_val,
        "sample_context": sample_context_val,
        "default_template": default_template_val,
        "playground_default_input": playground_default_input_val,
        "usage_map": usage_map_val,
        "auto_registered": auto_registered_val,
        "created_at": previous.get("created_at") or now,
        "created_by": previous.get("created_by") or updated_by,
        "updated_at": now,
        "updated_by": updated_by,
    }

    pg_record = {
        "prompt_id": prompt_id,
        "name": name,
        "template": default_template_val,
        "version": int(previous.get("version", 0)) + 1 if existing.data else 1,
        "is_active": True,
    }

    if existing.data:
        supabase.table("prompt_definitions").update(pg_record).eq("prompt_id", prompt_id).execute()
    else:
        supabase.table("prompt_definitions").insert(pg_record).execute()

    _invalidate_definition_cache()
    return record


def save_prompt_definition(
    prompt_id: str,
    payload: Dict[str, Any],
    updated_by: str,
) -> Dict[str, Any]:
    normalized_id = _normalize_prompt_id(prompt_id)
    built_in = PROMPT_DEFINITIONS.get(normalized_id)

    if built_in:
        now = _now_utc()
        supabase = get_supabase_client()
        existing = supabase.table("prompt_definitions").select("*").eq("prompt_id", normalized_id).execute()
        previous = existing.data[0] if existing.data else {}

        name_val = _safe_str(payload.get("name"), built_in.get("name", normalized_id), 180)
        template_val = _safe_str(
            payload.get("default_template"),
            built_in.get("default_template", ""),
            60000,
        )
        model_id_val = payload.get("model_id") or built_in.get("model_id")
        version_val = int(previous.get("version", 0)) + 1
        is_active_val = bool(payload.get("is_active", True))

        pg_record = {
            "prompt_id": normalized_id,
            "name": name_val,
            "template": template_val,
            "version": version_val,
            "is_active": is_active_val,
        }
        if model_id_val:
            pg_record["model_id"] = model_id_val

        if existing.data:
            supabase.table("prompt_definitions").update(pg_record).eq("prompt_id", normalized_id).execute()
        else:
            supabase.table("prompt_definitions").insert(pg_record).execute()

        _invalidate_definition_cache()
        bundle = get_prompt_bundle(normalized_id)
        if not bundle:
            raise ValueError(f"Prompt '{normalized_id}' não encontrado no registry.")
        return bundle

    _upsert_prompt_definition_document(normalized_id, payload, updated_by=updated_by)
    bundle = get_prompt_bundle(normalized_id)
    if not bundle:
        raise ValueError(f"Prompt '{normalized_id}' não encontrado no registry.")
    return bundle


def create_prompt_definition(
    prompt_id: str,
    payload: Dict[str, Any],
    updated_by: str,
) -> Dict[str, Any]:
    normalized_id = _normalize_prompt_id(prompt_id)
    existing = get_prompt_definition(normalized_id)
    if existing:
        raise ValueError(f"Prompt '{normalized_id}' já existe.")
    _upsert_prompt_definition_document(normalized_id, payload, updated_by=updated_by)
    bundle = get_prompt_bundle(normalized_id)
    if not bundle:
        raise ValueError(f"Prompt '{normalized_id}' não encontrado no registry.")
    return bundle


def ensure_prompt_definition(
    prompt_id: str,
    usage_hint: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    normalized_id = _normalize_prompt_id(prompt_id)
    existing = get_prompt_definition(normalized_id)
    if existing:
        if usage_hint:
            current_usage = _normalize_usage_map(existing.get("usage_map") or [])
            hinted = _normalize_usage_map([usage_hint])
            merged = _normalize_usage_map([*current_usage, *hinted])
            if merged != current_usage:
                save_prompt_definition(
                    normalized_id,
                    {
                        "name": existing.get("name"),
                        "group": existing.get("group"),
                        "kind": existing.get("kind"),
                        "description": existing.get("description"),
                        "sort_order": existing.get("sort_order"),
                        "placeholders": existing.get("placeholders"),
                        "sample_context": existing.get("sample_context"),
                        "playground_default_input": existing.get("playground_default_input"),
                        "usage_map": merged,
                        "auto_registered": bool(existing.get("auto_registered")),
                        "default_template": existing.get("default_template"),
                    },
                    updated_by="system:auto-register",
                )
                existing = get_prompt_definition(normalized_id) or existing
        return existing

    runtime_hint = usage_hint or _capture_runtime_usage_hint()
    default_payload = {
        "name": normalized_id.replace(".", " ").replace("_", " ").title(),
        "group": "Curadoria Pendente",
        "kind": "template",
        "description": "Prompt auto-cadastrado em runtime. Revise e ajuste pela tela de Curadoria.",
        "sort_order": 9999,
        "placeholders": [],
        "sample_context": {},
        "default_template": "TODO: Defina este prompt na Curadoria antes de uso em produção.",
        "playground_default_input": "Escreva uma chamada de teste para este prompt.",
        "usage_map": [runtime_hint] if runtime_hint else [],
        "auto_registered": True,
    }
    _upsert_prompt_definition_document(normalized_id, default_payload, updated_by="system:auto-register")
    ensured = get_prompt_definition(normalized_id)
    if not ensured:
        raise ValueError(f"Falha ao auto-cadastrar o prompt '{normalized_id}'.")
    return ensured


def _get_override_from_db(prompt_id: str) -> Optional[Dict[str, Any]]:
    try:
        supabase = get_supabase_client()
        result = supabase.table("prompt_overrides").select("*").eq("prompt_id", prompt_id).execute()
    except Exception:
        # Fail-open to defaults when DB is temporarily unavailable.
        return None

    if not result.data:
        return None
    row = result.data[0]
    row["id"] = prompt_id
    row["template"] = row.get("override_template", "")
    return row


def get_prompt_model_override(prompt_id: str) -> Optional[str]:
    try:
        supabase = get_supabase_client()
        result = supabase.table("prompt_model_overrides").select("*").eq("prompt_id", prompt_id).execute()
    except Exception:
        return None

    if not result.data:
        return None

    row = result.data[0]
    model_id = str(row.get("model_id") or "").strip()
    return model_id or None


def get_prompt_default_input(prompt_id: str) -> str:
    definition = get_prompt_definition(prompt_id)
    if definition:
        value = _safe_optional_str(definition.get("playground_default_input"), max_len=4000)
        if value:
            return value
    return PROMPT_PLAYGROUND_DEFAULT_INPUTS.get(prompt_id, "Escreva uma chamada de teste para avaliar este prompt.")


def get_prompt_override(prompt_id: str, use_cache: bool = True) -> Optional[Dict[str, Any]]:
    if use_cache:
        with _cache_lock:
            expires_at = _cache_expiration.get(prompt_id)
            if expires_at and expires_at > _now_utc():
                return _override_cache.get(prompt_id)

    data = _get_override_from_db(prompt_id)
    with _cache_lock:
        _override_cache[prompt_id] = data
        _cache_expiration[prompt_id] = _now_utc() + timedelta(seconds=PROMPT_CACHE_TTL_SECONDS)
    return data


def list_prompt_definitions() -> List[Dict[str, Any]]:
    items = list(_get_merged_prompt_definitions().values())
    items.sort(key=lambda item: (str(item.get("group", "")), int(item.get("sort_order", 9999)), str(item.get("name", ""))))
    return items


def _match_filter(definition: Dict[str, Any], group: Optional[str], search: Optional[str]) -> bool:
    normalized_group = (group or "").strip().lower()
    if normalized_group and normalized_group != "all":
        if (definition.get("group") or "").strip().lower() != normalized_group:
            return False

    term = (search or "").strip().lower()
    if not term:
        return True

    haystack = " ".join(
        [
            str(definition.get("id") or ""),
            str(definition.get("name") or ""),
            str(definition.get("group") or ""),
            str(definition.get("description") or ""),
        ]
    ).lower()
    return term in haystack


def get_prompt_bundle(prompt_id: str) -> Optional[Dict[str, Any]]:
    normalized_id = (prompt_id or "").strip()
    if not normalized_id:
        return None

    definition = get_prompt_definition(normalized_id)
    if not definition:
        return None

    override = get_prompt_override(normalized_id)
    model_override = get_prompt_model_override(normalized_id)
    is_overridden = bool(override and isinstance(override.get("template"), str) and override.get("template").strip())
    current_template = override.get("template") if is_overridden else definition.get("default_template", "")
    usage_map = _normalize_usage_map(definition.get("usage_map") or [])
    auto_registered = bool(definition.get("auto_registered"))
    curation_status = "needs_curation" if auto_registered else "ready"

    return {
        "id": definition.get("id"),
        "name": definition.get("name"),
        "group": definition.get("group"),
        "kind": definition.get("kind"),
        "description": definition.get("description"),
        "placeholders": definition.get("placeholders") or [],
        "sample_context": definition.get("sample_context") or {},
        "default_template": definition.get("default_template", ""),
        "current_template": current_template,
        "is_overridden": is_overridden,
        "version": int(override.get("version", 0)) if override else 0,
        "notes": override.get("notes") if override else None,
        "updated_by": override.get("updated_by") if override else None,
        "updated_at": override.get("updated_at") if override else None,
        "model_override": model_override,
        "playground_default_input": get_prompt_default_input(normalized_id),
        "sort_order": int(definition.get("sort_order", 9999)),
        "usage_map": usage_map,
        "source": definition.get("source") or ("custom" if definition.get("is_custom") else "built_in"),
        "is_custom": bool(definition.get("is_custom")),
        "auto_registered": auto_registered,
        "definition_updated_by": definition.get("updated_by"),
        "definition_updated_at": definition.get("updated_at"),
        "definition_created_by": definition.get("created_by"),
        "definition_created_at": definition.get("created_at"),
        "curation_status": curation_status,
    }


def list_prompt_bundles(group: Optional[str] = None, search: Optional[str] = None) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for definition in list_prompt_definitions():
        if not _match_filter(definition, group=group, search=search):
            continue
        bundle = get_prompt_bundle(definition["id"])
        if bundle:
            items.append(bundle)

    items.sort(key=lambda item: (str(item.get("group", "")), int(item.get("sort_order", 9999)), str(item.get("name", ""))))
    return items


def get_effective_prompt_template(prompt_id: str) -> str:
    normalized_id = (prompt_id or "").strip()
    definition = get_prompt_definition(normalized_id)
    if not definition:
        definition = ensure_prompt_definition(normalized_id)
    if not definition:
        raise ValueError(f"Prompt '{normalized_id}' não encontrado no registry.")

    override = get_prompt_override(normalized_id)
    if override and isinstance(override.get("template"), str) and override.get("template").strip():
        return override["template"]
    return str(definition.get("default_template") or "")


def render_prompt_template(prompt_id: str, context: Optional[Dict[str, Any]] = None) -> str:
    template = get_effective_prompt_template(prompt_id)
    values = _SafeFormatDict(context or {})
    try:
        return template.format_map(values)
    except Exception:
        # Keeps system resilient even with malformed custom templates.
        return template


def get_prompt_lines(prompt_id: str) -> List[str]:
    text = get_effective_prompt_template(prompt_id)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines


def get_prompt_text(prompt_id: str) -> str:
    return get_effective_prompt_template(prompt_id)


def get_prompt_preview(prompt_id: str) -> str:
    definition = get_prompt_definition(prompt_id)
    if not definition:
        raise ValueError(f"Prompt '{prompt_id}' não encontrado no registry.")
    sample = definition.get("sample_context") or {}
    return render_prompt_template(prompt_id, context=sample)


def save_prompt_override(prompt_id: str, template: str, updated_by: str, notes: Optional[str] = None) -> Dict[str, Any]:
    normalized_id = _normalize_prompt_id(prompt_id)
    definition = get_prompt_definition(normalized_id)
    if not definition:
        definition = ensure_prompt_definition(normalized_id)

    normalized_template = (template or "").strip()
    if not normalized_template:
        raise ValueError("Template não pode ser vazio.")

    previous = get_prompt_override(normalized_id, use_cache=False) or {}
    now = _now_utc()

    supabase = get_supabase_client()
    existing = supabase.table("prompt_overrides").select("*").eq("prompt_id", normalized_id).execute()
    pg_record = {
        "prompt_id": normalized_id,
        "override_template": normalized_template,
    }
    if existing.data:
        supabase.table("prompt_overrides").update(pg_record).eq("prompt_id", normalized_id).execute()
    else:
        supabase.table("prompt_overrides").insert(pg_record).execute()

    _invalidate_cache(normalized_id)
    return get_prompt_bundle(normalized_id) or {}


def clear_prompt_override(prompt_id: str) -> bool:
    normalized_id = _normalize_prompt_id(prompt_id)
    definition = get_prompt_definition(normalized_id)
    if not definition:
        raise ValueError(f"Prompt '{normalized_id}' não encontrado no registry.")

    supabase = get_supabase_client()
    existing = supabase.table("prompt_overrides").select("*").eq("prompt_id", normalized_id).execute()
    existed = bool(existing.data)
    if existed:
        supabase.table("prompt_overrides").delete().eq("prompt_id", normalized_id).execute()
    _invalidate_cache(normalized_id)
    return existed


def save_prompt_model_override(prompt_id: str, model_id: str, updated_by: str) -> Dict[str, Any]:
    normalized_id = _normalize_prompt_id(prompt_id)
    definition = get_prompt_definition(normalized_id)
    if not definition:
        definition = ensure_prompt_definition(normalized_id)

    normalized_model = (model_id or "").strip()
    if not normalized_model:
        raise ValueError("model_id não pode ser vazio.")

    supabase = get_supabase_client()
    existing = supabase.table("prompt_model_overrides").select("*").eq("prompt_id", normalized_id).execute()
    pg_record = {
        "prompt_id": normalized_id,
        "model_id": normalized_model,
    }
    if existing.data:
        supabase.table("prompt_model_overrides").update(pg_record).eq("prompt_id", normalized_id).execute()
    else:
        supabase.table("prompt_model_overrides").insert(pg_record).execute()
    return get_prompt_bundle(normalized_id) or {}


def clear_prompt_model_override(prompt_id: str) -> bool:
    normalized_id = _normalize_prompt_id(prompt_id)
    definition = get_prompt_definition(normalized_id)
    if not definition:
        raise ValueError(f"Prompt '{normalized_id}' não encontrado no registry.")

    supabase = get_supabase_client()
    existing = supabase.table("prompt_model_overrides").select("*").eq("prompt_id", normalized_id).execute()
    existed = bool(existing.data)
    if existed:
        supabase.table("prompt_model_overrides").delete().eq("prompt_id", normalized_id).execute()
    return existed
