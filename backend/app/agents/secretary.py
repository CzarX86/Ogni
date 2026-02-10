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
from app.agents.tools.whatsapp import WhatsAppTools
from app.agents.tools.invitations import InvitationTools
from app.agents.prompts import get_secretary_system_prompt, SECRETARY_DESCRIPTION, SECRETARY_ADDITIONAL_INSTRUCTIONS
from app.agents.tools.memory import MemoryTools
from app.agents.tools.knowledge import ClinicalKnowledgeTools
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
        self.whatsapp_tools = WhatsAppTools(tenant_id)
        self.invitation_tools = InvitationTools(tenant_id)
        self.memory_tools = MemoryTools(tenant_id)
        self.knowledge_tools = ClinicalKnowledgeTools(tenant_id)

        # Configuration and Model Setup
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
        
        # Fetch Tenant Configurations
        tenant_config = {}
        try:
            config_doc = firebase_service.db.collection("tenant_configs").document(tenant_id).get()
            if config_doc.exists:
                tenant_config = config_doc.to_dict()
        except Exception as e:
            print(f"Error fetching tenant config: {e}")

        custom_instructions = tenant_config.get("custom_instructions", "")
        enabled_tool_keys = tenant_config.get("enabled_tools", None) # If None, all are enabled

        system_prompt = get_secretary_system_prompt(day_of_week, formatted_date, formatted_time)
        if custom_instructions:
            system_prompt += f"\n\n<instrucoes_personalizadas_do_psicologo>\n{custom_instructions}\n</instrucoes_personalizadas_do_psicologo>"

        # Storage and Memory
        storage = FirestoreDb(
            db_client=firebase_service.db,
            session_collection="ai_sessions"
        )

        # Build Tool List with Feature Flags
        all_tools = {
            "scheduler": [
                self.scheduler_tools.list_appointments, 
                self.scheduler_tools.check_availability,
                self.scheduler_tools.cancel_mass_appointments,
                self.scheduler_tools.update_slot_status,
                self.scheduler_tools.scan_agenda_for_nudges
            ],
            "patients": [
                self.patient_tools.search_patients,
                self.patient_tools.get_patient_details,
                self.patient_tools.add_evolution_note,
                self.patient_tools.analyze_patient_trends,
                self.patient_tools.create_patient
            ],
            "financial": [
                self.financial_tools.get_financial_summary,
                self.financial_tools.create_financial_record
            ],
            "ui": [
                self.bridge_tools.suggest_ui_action,
                self.bridge_tools.suggest_quick_replies
            ],
            "whatsapp": [
                self.whatsapp_tools.send_whatsapp_message,
                self.whatsapp_tools.check_whatsapp_connection
            ],
            "invitations": [
                self.invitation_tools.send_registration_invitation
            ],
            "memory": [
                self.memory_tools.store_preference,
                self.memory_tools.get_preferences,
                self.memory_tools.forget_preference,
                self.memory_tools.update_preference
            ],
            "knowledge": [
                self.knowledge_tools.search_clinical_knowledge
            ]
        }

        selected_tools = []
        if enabled_tool_keys is None:
            # All enabled
            for tool_list in all_tools.values():
                selected_tools.extend(tool_list)
        else:
            for key in enabled_tool_keys:
                if key in all_tools:
                    selected_tools.extend(all_tools[key])
            # UI and Memory tools are usually essential for the system to work well, 
            # but we follow the user's list if provided strictly. 
            # Let's ensure 'ui' and 'memory' are included if not specified? 
            # For now, we trust the tenant_config.

        self.agent = Agent(
            model=model,
            db=storage,
            session_id=self.tenant_id,
            add_history_to_context=True,
            num_history_messages=20,
            description=SECRETARY_DESCRIPTION,
            instructions=[system_prompt] + SECRETARY_ADDITIONAL_INSTRUCTIONS,
            tools=selected_tools,
            markdown=True
        )

    async def get_response(self, user_message: str, images: Optional[List[str]] = None):
        # Tracking AI activity
        with self.agent_manager.track("VirtualSecretary"):
            # Run the agent
            response = self.agent.run(user_message, images=images)
        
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
