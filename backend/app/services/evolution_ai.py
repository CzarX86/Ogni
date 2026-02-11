from typing import Optional
import os
import difflib
import re
from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.models.deepseek import DeepSeek
from app.services.usage_tracker import usage_tracker
from app.services.agent_manager import get_agent_manager
from app.services.prompt_registry import get_prompt_lines


class EvolutionAIService:
    """
    Service to process informal session drafts into professional clinical evolution records.
    """
    def __init__(self, tenant_id: str, model_id: Optional[str] = None, user_id: Optional[str] = None):
        self.tenant_id = tenant_id
        self.user_id = user_id or tenant_id
        self.agent_manager = get_agent_manager(tenant_id)
        self.prompt_version = os.getenv("EVOLUTION_PROMPT_VERSION", "evolution-v1")
        
        # Configuration
        if model_id:
            self.provider = "deepseek" if "deepseek" in model_id.lower() else "openai"
        else:
            self.provider = os.getenv("AI_PROVIDER", "openai").lower()
            
        if self.provider == "deepseek":
            model_id = model_id or os.getenv("AI_MODEL_ID", "deepseek-chat")
            api_key = os.getenv("DEEPSEEK_API_KEY")
            model = DeepSeek(id=model_id, api_key=api_key)
        else:
            model_id = model_id or os.getenv("AI_MODEL_ID", "gpt-4o-mini")
            api_key = os.getenv("OPENAI_API_KEY")
            model = OpenAIChat(id=model_id, api_key=api_key)

        instructions = get_prompt_lines("evolution.instructions")

        self.agent = Agent(
            model=model,
            description="You are a clinical writing assistant for psychologists.",
            instructions=instructions,
            markdown=False
        )

    @staticmethod
    def _normalize_text(text: str) -> str:
        cleaned = (text or "").lower()
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned.strip()

    @staticmethod
    def _extract_keywords(text: str) -> set[str]:
        stopwords = {
            "a", "o", "os", "as", "um", "uma", "de", "do", "da", "dos", "das", "e", "ou",
            "com", "sem", "por", "para", "na", "no", "nas", "nos", "em", "que", "se", "ao",
            "aos", "à", "às", "foi", "ser", "estar", "hoje", "ontem", "amanha", "amanhã",
            "ele", "ela", "eles", "elas", "eu", "tu", "você", "vocês", "nós", "me", "te",
            "lhe", "dela", "dele", "isso", "isto", "aquele", "aquela",
        }
        tokens = re.findall(r"[a-zA-ZÀ-ÿ0-9]{4,}", (text or "").lower())
        return {tok for tok in tokens if tok not in stopwords}

    def _compute_fidelity_metrics(self, draft: str, output: str) -> dict:
        draft_norm = self._normalize_text(draft)
        output_norm = self._normalize_text(output)

        similarity = difflib.SequenceMatcher(a=draft_norm, b=output_norm).ratio()

        draft_keywords = self._extract_keywords(draft_norm)
        output_keywords = self._extract_keywords(output_norm)
        if draft_keywords:
            overlap = draft_keywords.intersection(output_keywords)
            keyword_coverage = len(overlap) / len(draft_keywords)
        else:
            keyword_coverage = 1.0

        return {
            "similarity_ratio": round(similarity, 4),
            "keyword_coverage": round(keyword_coverage, 4),
            "draft_keyword_count": len(draft_keywords),
        }

    def _build_input_prompt(self, draft: str) -> str:
        return (
            "Transforme o rascunho clínico abaixo em evolução profissional em pt-BR.\n"
            "REGRAS CRÍTICAS:\n"
            "- Use EXCLUSIVAMENTE informações que existem no rascunho original.\n"
            "- Preserve fatos, eventos, sintomas e contexto mencionados no rascunho.\n"
            "- NÃO invente nomes, datas, histórico, diagnóstico, medicação, risco ou eventos não citados.\n"
            "- NÃO seja opinativo e NÃO faça inferências clínicas além do texto fornecido.\n"
            "- Se algo estiver ambíguo, descreva como relato do paciente sem concluir além do texto.\n"
            "- NÃO use estrutura fixa (ex.: Observações Subjetivas/Achados Objetivos/Intervenções/Plano) se o rascunho não trouxer base suficiente.\n"
            "- Se optar por seções, preencha apenas as que tiverem evidência explícita no rascunho; omita as demais.\n"
            "- Se o rascunho for curto ou vago, apenas reescreva de forma fiel e concisa, sem expandir.\n"
            "- Entregue apenas a evolução final.\n\n"
            "<RASCUNHO_ORIGINAL>\n"
            f"{draft}\n"
            "</RASCUNHO_ORIGINAL>"
        )

    @staticmethod
    def _is_low_information_draft(draft: str) -> bool:
        tokens = re.findall(r"[a-zA-ZÀ-ÿ0-9]+", (draft or "").strip().lower())
        long_tokens = [tok for tok in tokens if len(tok) >= 4]
        return len(tokens) < 5 or len(long_tokens) < 3

    @staticmethod
    def _sanitize_minimal_text(text: str) -> str:
        cleaned = re.sub(r"\s+", " ", (text or "").strip())
        if not cleaned:
            return ""
        return cleaned[0].upper() + cleaned[1:]

    async def process_draft(self, draft: str):
        """
        Processes a draft and returns the expanded professional clinical record.
        """
        if self._is_low_information_draft(draft):
            minimal = self._sanitize_minimal_text(draft)
            usage_log = usage_tracker.log_usage(
                tenant_id=self.tenant_id,
                user_id=self.user_id,
                agent_name="EvolutionAI",
                function_name="process_draft",
                model=self.agent.model.id,
                input_tokens=0,
                output_tokens=0,
                provider=self.provider,
                call_type="user_automation",
                context_type="evolution_draft",
                input_text=draft,
                output_text=minimal,
                metadata={
                    "prompt_version": self.prompt_version,
                    "quality_guardrail": {
                        "flagged_low_fidelity": False,
                        "fallback_low_information": True,
                    },
                },
            )
            return minimal, usage_log, {
                "prompt_version": self.prompt_version,
                "model_id": self.agent.model.id,
                "provider": self.provider,
                "quality_guardrail": {
                    "flagged_low_fidelity": False,
                    "fallback_low_information": True,
                },
            }

        prompt_input = self._build_input_prompt(draft)
        with self.agent_manager.track("EvolutionAI"):
            response = self.agent.run(prompt_input)

        response_content = (getattr(response, "content", "") or "").strip()
        metrics = self._compute_fidelity_metrics(draft, response_content)
        quality_flag = (
            metrics["similarity_ratio"] < float(os.getenv("EVOLUTION_MIN_SIMILARITY", "0.18"))
            or metrics["keyword_coverage"] < float(os.getenv("EVOLUTION_MIN_KEYWORD_COVERAGE", "0.55"))
        )
        
        # Logging usage
        usage = getattr(response, 'usage', None)
        input_tokens = 0
        output_tokens = 0
        
        if usage:
            input_tokens = getattr(usage, 'prompt_tokens', 0)
            output_tokens = getattr(usage, 'completion_tokens', 0)
            
        usage_log = usage_tracker.log_usage(
            tenant_id=self.tenant_id,
            user_id=self.user_id,
            agent_name="EvolutionAI",
            function_name="process_draft",
            model=self.agent.model.id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            provider=self.provider,
            call_type="user_automation",
            context_type="evolution_draft",
            input_text=draft,
            output_text=response_content,
            metadata={
                "prompt_version": self.prompt_version,
                "quality_guardrail": {
                    "min_similarity": float(os.getenv("EVOLUTION_MIN_SIMILARITY", "0.18")),
                    "min_keyword_coverage": float(os.getenv("EVOLUTION_MIN_KEYWORD_COVERAGE", "0.55")),
                    "flagged_low_fidelity": quality_flag,
                    **metrics,
                },
            },
        )

        return response_content, usage_log, {
            "prompt_version": self.prompt_version,
            "model_id": self.agent.model.id,
            "provider": self.provider,
            "quality_guardrail": {
                "min_similarity": float(os.getenv("EVOLUTION_MIN_SIMILARITY", "0.18")),
                "min_keyword_coverage": float(os.getenv("EVOLUTION_MIN_KEYWORD_COVERAGE", "0.55")),
                "flagged_low_fidelity": quality_flag,
                **metrics,
            },
        }

# Helper function
def get_evolution_ai_service(tenant_id: str, user_id: Optional[str] = None, model_id: Optional[str] = None):
    return EvolutionAIService(tenant_id=tenant_id, user_id=user_id, model_id=model_id)
