from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime
import json
import os
import re

from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.models.deepseek import DeepSeek

from app.models.schemas import Appointment, EvolutionNote, Patient
from app.services.agent_manager import get_agent_manager
from app.services.usage_tracker import usage_tracker
from app.services.prompt_registry import get_prompt_lines, render_prompt_template


class ClinicalAIUnavailableError(RuntimeError):
    """Raised when AI model/provider is not configured for clinical generation."""


class ClinicalAIResponseError(RuntimeError):
    """Raised when AI response is malformed for the requested clinical workflow."""


class ClinicalAIService:
    """
    Centralized AI service for clinical workflows:
    - Pre-consultation report generation
    - Follow-up/tracker suggestions
    """

    def __init__(self, tenant_id: str, model_id: Optional[str] = None, user_id: Optional[str] = None):
        self.tenant_id = tenant_id
        self.user_id = user_id or tenant_id
        self.agent_manager = get_agent_manager(tenant_id)
        self.pre_prompt_version = os.getenv("CLINICAL_PRE_PROMPT_VERSION", "clinical-pre-v1")
        self.followup_prompt_version = os.getenv("CLINICAL_FOLLOWUP_PROMPT_VERSION", "clinical-followup-v1")
        self.provider = "openai"
        self.model_id: Optional[str] = None
        self.agent: Optional[Agent] = None
        base_instructions = get_prompt_lines("clinical.base_instructions")

        if model_id:
            self.provider = "deepseek" if "deepseek" in model_id.lower() else "openai"
        else:
            self.provider = os.getenv("AI_PROVIDER", "openai").lower()

        if self.provider == "deepseek":
            self.model_id = model_id or os.getenv("AI_MODEL_ID", "deepseek-chat")
            api_key = os.getenv("DEEPSEEK_API_KEY")
            if api_key:
                model = DeepSeek(id=self.model_id, api_key=api_key)
                self.agent = Agent(
                    model=model,
                    description="Assistente clínico para psicólogos.",
                    instructions=base_instructions,
                    markdown=False,
                )
        else:
            self.model_id = model_id or os.getenv("AI_MODEL_ID", "gpt-4o-mini")
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                model = OpenAIChat(id=self.model_id, api_key=api_key)
                self.agent = Agent(
                    model=model,
                    description="Assistente clínico para psicólogos.",
                    instructions=base_instructions,
                    markdown=False,
                )

    def _extract_json(self, text: str) -> Any:
        if not text:
            return None

        raw = text.strip()
        if raw.startswith("```"):
            raw = re.sub(r"^```(?:json)?", "", raw).strip()
            raw = re.sub(r"```$", "", raw).strip()

        try:
            return json.loads(raw)
        except Exception:
            pass

        match = re.search(r"(\{.*\}|\[.*\])", raw, re.DOTALL)
        if not match:
            return None

        try:
            return json.loads(match.group(1))
        except Exception:
            return None

    def _notes_snippet(self, notes: List[EvolutionNote], max_items: int = 8) -> str:
        if not notes:
            return "Sem evoluções anteriores."
        ordered = sorted(notes, key=lambda n: n.date, reverse=True)[:max_items]
        blocks = []
        for note in ordered:
            blocks.append(f"- [{note.date.strftime('%Y-%m-%d')}] {note.content}")
        return "\n".join(blocks)

    def _fallback_pre_report(
        self,
        patient: Patient,
        appointment: Appointment,
        notes: List[EvolutionNote],
        recent_appointments: List[Appointment],
    ) -> Dict[str, Any]:
        risk_keywords = ["suic", "autoagress", "violên", "violenc", "crise", "pânico", "panico"]
        text_base = " ".join([n.content.lower() for n in notes[:8]])
        risk_hits = [kw for kw in risk_keywords if kw in text_base]

        last_note = notes[0].content if notes else "Sem evolução registrada."
        last_note_short = last_note[:350] + ("..." if len(last_note) > 350 else "")

        return {
            "clinical_summary": f"Paciente {patient.name}. Última evolução: {last_note_short}",
            "progress_signals": [
                "Manter continuidade do plano terapêutico.",
                f"Evoluções analisadas: {len(notes)}.",
                f"Consultas históricas localizadas: {len(recent_appointments)}.",
            ],
            "risk_alerts": (
                [f"Palavra-chave de risco encontrada no histórico: '{hit}'." for hit in risk_hits]
                if risk_hits
                else ["Sem alertas críticos explícitos nas últimas evoluções."]
            ),
            "session_focus": [
                "Retomar combinados da última sessão.",
                "Atualizar eventos da semana e gatilhos.",
                "Checar adesão aos acordos terapêuticos.",
            ],
            "recommended_interventions": [
                "Revisão estruturada da evolução recente.",
                "Definição de micro-metas entre sessões.",
            ],
            "questions_for_session": [
                "O que mudou desde o último encontro?",
                "Quais situações foram mais desafiadoras nesta semana?",
                "Qual combinado foi mais difícil de manter?",
            ],
        }

    @staticmethod
    def _to_str_list(value: Any) -> List[str]:
        if isinstance(value, list):
            normalized = [str(item).strip() for item in value if str(item).strip()]
            return normalized
        if isinstance(value, str) and value.strip():
            return [value.strip()]
        return []

    async def generate_pre_consultation_report(
        self,
        patient: Patient,
        appointment: Appointment,
        notes: List[EvolutionNote],
        recent_appointments: List[Appointment],
    ) -> Tuple[Dict[str, Any], Optional[Any]]:
        if not self.agent:
            raise ClinicalAIUnavailableError(
                "Provedor de IA indisponível para pré-consulta. Verifique OPENAI_API_KEY/DEEPSEEK_API_KEY."
            )

        payload = {
            "patient": {
                "id": patient.id,
                "name": patient.name,
                "modality": patient.modality,
                "recurrence": patient.recurrence,
            },
            "appointment": {
                "id": appointment.id,
                "start_time": appointment.start_time.isoformat(),
                "type": appointment.type,
                "status": appointment.status,
            },
            "recent_notes": self._notes_snippet(notes),
            "recent_appointments_count": len(recent_appointments),
            "now_utc": datetime.utcnow().isoformat(),
        }

        prompt = render_prompt_template(
            "clinical.pre_report_template",
            context={
                "payload_json": json.dumps(payload, ensure_ascii=False),
            },
        )

        with self.agent_manager.track("PreConsultationAI"):
            response = self.agent.run(prompt)

        raw_content = getattr(response, "content", "")
        parsed = self._extract_json(raw_content)
        if not isinstance(parsed, dict):
            raise ClinicalAIResponseError("A IA retornou formato inválido para o relatório pré-consulta.")

        report = {
            "clinical_summary": str(parsed.get("clinical_summary") or "").strip(),
            "progress_signals": self._to_str_list(parsed.get("progress_signals")),
            "risk_alerts": self._to_str_list(parsed.get("risk_alerts")),
            "session_focus": self._to_str_list(parsed.get("session_focus")),
            "recommended_interventions": self._to_str_list(parsed.get("recommended_interventions")),
            "questions_for_session": self._to_str_list(parsed.get("questions_for_session")),
        }

        if not report["clinical_summary"]:
            raise ClinicalAIResponseError("A IA não retornou resumo clínico válido para o pré-relatório.")

        usage = getattr(response, "usage", None)
        input_tokens = getattr(usage, "prompt_tokens", 0) if usage else 0
        output_tokens = getattr(usage, "completion_tokens", 0) if usage else 0

        usage_log = usage_tracker.log_usage(
            tenant_id=self.tenant_id,
            user_id=self.user_id,
            agent_name="PreConsultationAI",
            function_name="generate_pre_consultation_report",
            model=self.model_id or "unknown",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            provider=self.provider,
            call_type="user_automation",
            context_type="pre_consultation_report",
            input_text=prompt,
            output_text=json.dumps(report, ensure_ascii=False),
            metadata={
                "prompt_version": self.pre_prompt_version,
            },
        )

        return report, usage_log

    def _fallback_followups(self, source_text: str, notes: List[EvolutionNote]) -> List[Dict[str, Any]]:
        base = (source_text or "").strip()
        if not base and notes:
            base = notes[0].content
        lowered = base.lower()

        suggestions: List[Dict[str, Any]] = []

        quantity_matches = re.findall(r"(\d+(?:[.,]\d+)?)\s*(litros?|l|minutos?|min|vezes?|dias?)", lowered)
        for idx, (raw_value, raw_unit) in enumerate(quantity_matches[:3]):
            value = float(raw_value.replace(",", "."))
            unit = "litros" if raw_unit in {"l", "litro", "litros"} else raw_unit
            suggestions.append(
                {
                    "title": f"Meta de {unit}",
                    "description": "Acompanhamento sugerido a partir do combinado terapêutico.",
                    "target_value": value,
                    "current_value": 0.0,
                    "unit": unit,
                    "frequency": "diario",
                }
            )

        if "sono" in lowered:
            suggestions.append(
                {
                    "title": "Rotina de sono",
                    "description": "Monitorar qualidade do sono ao longo da semana.",
                    "target_value": 7.0,
                    "current_value": 0.0,
                    "unit": "horas",
                    "frequency": "diario",
                }
            )

        if "ansiedad" in lowered:
            suggestions.append(
                {
                    "title": "Registro de ansiedade",
                    "description": "Registrar intensidade da ansiedade e gatilhos.",
                    "target_value": 7.0,
                    "current_value": 0.0,
                    "unit": "escala_0_10",
                    "frequency": "diario",
                }
            )

        if not suggestions and base:
            suggestions.append(
                {
                    "title": "Combinado terapêutico da sessão",
                    "description": base[:220],
                    "target_value": None,
                    "current_value": None,
                    "unit": None,
                    "frequency": "semanal",
                }
            )

        unique_titles = set()
        normalized: List[Dict[str, Any]] = []
        for item in suggestions:
            title = (item.get("title") or "").strip()
            if not title or title in unique_titles:
                continue
            unique_titles.add(title)
            normalized.append(item)

        return normalized[:5]

    async def suggest_followups(
        self,
        patient: Patient,
        source_text: str,
        notes: List[EvolutionNote],
    ) -> Tuple[List[Dict[str, Any]], Optional[Any]]:
        fallback = self._fallback_followups(source_text, notes)
        if not self.agent:
            return fallback, None

        payload = {
            "patient_name": patient.name,
            "source_text": source_text,
            "recent_notes": self._notes_snippet(notes, max_items=5),
        }

        prompt = render_prompt_template(
            "clinical.followup_template",
            context={
                "payload_json": json.dumps(payload, ensure_ascii=False),
            },
        )

        with self.agent_manager.track("FollowUpAI"):
            response = self.agent.run(prompt)

        parsed = self._extract_json(getattr(response, "content", ""))
        suggestions = fallback
        if isinstance(parsed, list):
            normalized: List[Dict[str, Any]] = []
            for item in parsed:
                if not isinstance(item, dict):
                    continue
                title = str(item.get("title") or "").strip()
                if not title:
                    continue
                normalized.append(
                    {
                        "title": title[:120],
                        "description": str(item.get("description") or "").strip()[:360] or None,
                        "target_value": item.get("target_value"),
                        "current_value": item.get("current_value"),
                        "unit": str(item.get("unit")).strip()[:40] if item.get("unit") is not None else None,
                        "frequency": str(item.get("frequency") or "semanal").strip().lower(),
                    }
                )
            if normalized:
                suggestions = normalized[:5]

        usage = getattr(response, "usage", None)
        input_tokens = getattr(usage, "prompt_tokens", 0) if usage else 0
        output_tokens = getattr(usage, "completion_tokens", 0) if usage else 0

        usage_log = usage_tracker.log_usage(
            tenant_id=self.tenant_id,
            user_id=self.user_id,
            agent_name="FollowUpAI",
            function_name="suggest_followups",
            model=self.model_id or "unknown",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            provider=self.provider,
            call_type="user_automation",
            context_type="followup_suggestions",
            input_text=prompt,
            output_text=json.dumps(suggestions, ensure_ascii=False),
            metadata={
                "prompt_version": self.followup_prompt_version,
            },
        )

        return suggestions, usage_log

    def render_pre_report_markdown(self, patient: Patient, appointment: Appointment, report: Dict[str, Any]) -> str:
        def _lines(items: Any) -> str:
            if isinstance(items, list):
                return "\n".join([f"- {str(item)}" for item in items]) or "- Sem itens."
            return f"- {str(items)}"

        parts = [
            f"# Relatório Pré-Consulta - {patient.name}",
            f"- Gerado em: {datetime.utcnow().strftime('%d/%m/%Y %H:%M UTC')}",
            f"- Consulta: {appointment.start_time.strftime('%d/%m/%Y %H:%M')}",
            "",
            "## Resumo Clínico",
            str(report.get("clinical_summary") or "Sem resumo."),
            "",
            "## Sinais de Progresso",
            _lines(report.get("progress_signals")),
            "",
            "## Alertas / Atenção",
            _lines(report.get("risk_alerts")),
            "",
            "## Foco Sugerido para a Sessão",
            _lines(report.get("session_focus")),
            "",
            "## Intervenções Sugeridas",
            _lines(report.get("recommended_interventions")),
            "",
            "## Perguntas Norteadoras",
            _lines(report.get("questions_for_session")),
        ]
        return "\n".join(parts).strip()


def get_clinical_ai_service(tenant_id: str, user_id: Optional[str] = None, model_id: Optional[str] = None):
    return ClinicalAIService(tenant_id=tenant_id, model_id=model_id, user_id=user_id)
