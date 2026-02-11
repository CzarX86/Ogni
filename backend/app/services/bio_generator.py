from typing import Optional, Dict
import os
from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.models.deepseek import DeepSeek
from app.services.usage_tracker import usage_tracker
from app.services.agent_manager import get_agent_manager
from app.services.prompt_registry import get_prompt_lines, render_prompt_template

class BioGeneratorService:
    """
    Service to generate professional bios for psychologists based on technical details.
    """
    def __init__(self, tenant_id: str, model_id: Optional[str] = None, user_id: Optional[str] = None):
        self.tenant_id = tenant_id
        self.user_id = user_id or tenant_id
        self.agent_manager = get_agent_manager(tenant_id)
        self.prompt_version = os.getenv("BIO_PROMPT_VERSION", "bio-v1")
        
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

        instructions = get_prompt_lines("bio.instructions")

        self.agent = Agent(
            model=model,
            description="Você é um assistente de escrita de bios para psicólogos.",
            instructions=instructions,
            markdown=True
        )

    async def generate_bio(self, details: Dict):
        """
        Generates a bio based on the provided details and fine-tuning parameters.
        """
        persona_map = {
            "first_person": "Escreva na primeira pessoa do singular (ex: 'Eu sou...', 'Minha prática...').",
            "third_person": f"Escreva na terceira pessoa (ex: 'O Dr. {details.get('name', 'Profissional')} é...', 'Sua prática...')."
        }
        
        length_map = {
            "short": "Seja muito breve e conciso (máximo 2-3 frases). Ideal para Instagram/Twitter.",
            "medium": "Tamanho padrão (4-6 frases). Ideal para seções 'Sobre' ou LinkedIn.",
            "long": "Mais detalhado e expansivo (7-10 frases), sem ser prolixo."
        }
        
        prompt = render_prompt_template(
            "bio.generation_template",
            context={
                "name": details.get("name", "Não informado"),
                "approach": details.get("approach", "Não informada"),
                "specialties": details.get("specialties", "Não informadas"),
                "target_audience": details.get("target_audience", "Geral"),
                "experience_years": details.get("experience_years", "Não informado"),
                "persona_instruction": persona_map.get(details.get("persona", "first_person")),
                "sentiment": details.get("sentiment", "empático"),
                "length_instruction": length_map.get(details.get("length", "medium")),
            },
        )
        
        with self.agent_manager.track("BioGenerator"):
            response = self.agent.run(prompt)
        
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
            agent_name="BioGenerator",
            function_name="generate_bio",
            model=self.agent.model.id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            provider=self.provider,
            call_type="user_automation",
            context_type="bio_generation",
            input_text=prompt,
            output_text=response.content,
            metadata={
                "prompt_version": self.prompt_version,
            },
        )
        
        return response.content, usage_log

# Helper function
def get_bio_generator_service(tenant_id: str, user_id: Optional[str] = None, model_id: Optional[str] = None):
    return BioGeneratorService(tenant_id=tenant_id, user_id=user_id, model_id=model_id)
