from typing import Optional
from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.models.deepseek import DeepSeek
from app.services.usage_tracker import usage_tracker
from app.services.agent_manager import get_agent_manager
from app.agents.tools.scheduler import SchedulerTools
from app.agents.tools.patients import PatientTools
from app.agents.tools.financial import FinancialTools
from app.agents.tools.bridge import BridgeTools
from app.services.firebase import firebase_service
from agno.db.firestore import FirestoreDb
from datetime import datetime
import os

class RorschSecretary:
    def __init__(self, tenant_id: str, model_id: Optional[str] = None):
        self.tenant_id = tenant_id
        self.agent_manager = get_agent_manager(tenant_id)
        self.actions = []  # List to collect UI actions during a run
        
        # Tools
        self.scheduler_tools = SchedulerTools(tenant_id)
        self.patient_tools = PatientTools(tenant_id)
        self.financial_tools = FinancialTools(tenant_id)
        self.bridge_tools = BridgeTools(self.actions)

        # Configuration
        if model_id:
            # Simple heuristic for provider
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
            
        # Dynamic instructions
        current_time = datetime.now()
        day_of_week = current_time.strftime("%A")
        formatted_date = current_time.strftime("%Y-%m-%d")
        formatted_time = current_time.strftime("%H:%M")
        
        instructions = [
            f"Today is {day_of_week}, {formatted_date}. Current time is {formatted_time}.",
            "Help patients schedule, reschedule, or cancel appointments.",
            "Be empathetic, professional, and clear.",
            "Always refer to the psychologist's availability rules.",
            "You have access to the psychologist's agenda, patient records, and financial summaries.",
            "If asked about availability, use the `check_availability` or `list_appointments` tools.",
            "If asked about patients, use `search_patients` or `get_patient_details` to provide accurate info.",
            "If asked about financial status, use `get_financial_summary`.",
            "You can help add session notes using `add_evolution_note`. If the user provides a summary of a session, offer to save it.",
            "UI AUTOMATION: If the user wants to register a patient, start a new evaluation, or perform a specific task, use `suggest_ui_action` to help them fill fields automatically. Pass a clean JSON object with the data.",
            "CRITICAL: Do not show your internal reasoning, chain of thought, or <thought> blocks in the final response.",
            "Respond directly and naturally to the user.",
            "If using DeepSeek, be concise as you are a chat assistant."
        ]

        # Storage and Memory
        storage = FirestoreDb(
            db_client=firebase_service.db,
            session_collection="ai_sessions"
        )

        self.agent = Agent(
            model=model,
            db=storage,
            session_id=self.tenant_id,
            add_history_to_context=True,
            num_history_messages=20,
            description="You are a helpful virtual secretary for a psychologist named RorschApp Secretary.",
            instructions=instructions,
            tools=[
                self.scheduler_tools.list_appointments, 
                self.scheduler_tools.check_availability,
                self.patient_tools.search_patients,
                self.patient_tools.get_patient_details,
                self.patient_tools.add_evolution_note,
                self.financial_tools.get_financial_summary,
                self.bridge_tools.suggest_ui_action
            ],
            markdown=True
        )

    async def get_response(self, user_message: str):
        # Tracking AI activity
        with self.agent_manager.track("VirtualSecretary"):
            # Run the agent
            response = self.agent.run(user_message)
        
        # Logging usage
        usage = getattr(response, 'usage', None)
        # DeepSeek usage might be structured differently or not present in the same way depending on Agno's normalization
        # We'll try to extract safely
        input_tokens = 0
        output_tokens = 0
        
        if usage:
            input_tokens = getattr(usage, 'prompt_tokens', 0)
            output_tokens = getattr(usage, 'completion_tokens', 0)
            
        usage_tracker.log_usage(
            tenant_id=self.tenant_id,
            agent_name="VirtualSecretary",
            function_name="get_response",
            model=self.agent.model.id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            provider=self.provider
        )
        
        return response.content, self.actions
