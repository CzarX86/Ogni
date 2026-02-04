from typing import Optional
import os
from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.models.deepseek import DeepSeek
from app.services.usage_tracker import usage_tracker
from app.services.agent_manager import get_agent_manager
from app.services.firebase import firebase_service

class EvolutionAIService:
    """
    Service to process informal session drafts into professional clinical evolution records.
    """
    def __init__(self, tenant_id: str, model_id: Optional[str] = None):
        self.tenant_id = tenant_id
        self.agent_manager = get_agent_manager(tenant_id)
        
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

        instructions = [
            "You are a professional clinical assistant for psychologists.",
            "Your task is to transform informal session notes or drafts into formal, professional clinical evolution records.",
            "Maintenance of professional tone is critical. Use precise clinical language while remaining faithful to the original draft details.",
            "Format the output clearly, typically using a structure like: Objective Findings, Subjective Observations, Interventions, and Plan/Next Steps.",
            "Avoid introducing clinical interpretations not present or implied in the draft.",
            "The output should be in Portuguese (pt-BR) as the drafts will be in Portuguese.",
            "CRITICAL: Do not show your internal reasoning, chain of thought, or <thought> blocks in the final response.",
            "Respond directly with the expanded record only."
        ]

        self.agent = Agent(
            model=model,
            description="You are a clinical writing assistant for psychologists.",
            instructions=instructions,
            markdown=True
        )

    async def process_draft(self, draft: str) -> str:
        """
        Processes a draft and returns the expanded professional clinical record.
        """
        with self.agent_manager.track("EvolutionAI"):
            response = self.agent.run(draft)
        
        # Logging usage
        usage = getattr(response, 'usage', None)
        input_tokens = 0
        output_tokens = 0
        
        if usage:
            input_tokens = getattr(usage, 'prompt_tokens', 0)
            output_tokens = getattr(usage, 'completion_tokens', 0)
            
        usage_tracker.log_usage(
            tenant_id=self.tenant_id,
            agent_name="EvolutionAI",
            function_name="process_draft",
            model=self.agent.model.id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            provider=self.provider
        )
        
        return response.content

# Helper function
def get_evolution_ai_service(tenant_id: str):
    return EvolutionAIService(tenant_id)
