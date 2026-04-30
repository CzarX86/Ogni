"""Patient Care Agent Module

Specialized agent for patient records and clinical operations.
"""
from typing import Optional, Dict, Any
from agno.agent import Agent
from app.agents.tools.patients import PatientTools
from app.services.ai_model_factory import create_ai_model


class PatientCareAgent:
    """Agent specialized in patient care and records management."""
    
    def __init__(self, tenant_id: str, model_id: Optional[str] = None):
        self.tenant_id = tenant_id
        self.model_id = model_id or "gpt-4o-mini"
        
        # Initialize tools
        self.patient_tools = PatientTools(tenant_id)
        
        # Create model
        self.model = create_ai_model(
            model_id=self.model_id,
            provider="openai",
            raise_on_missing_key=True,
        )
        
        # Create specialized agent
        self.agent = Agent(
            name="PatientCareSpecialist",
            model=self.model,
            tools=self.patient_tools.get_tools(),
            instructions=[
                "You are a patient care specialist assistant for a psychology practice.",
                "Your role is to help manage patient records and clinical information.",
                "",
                "CAPABILITIES:",
                "- Search and retrieve patient information",
                "- Create new patient registrations",
                "- Get detailed patient history and notes",
                "- Add evolution notes to patient records",
                "- Analyze patient treatment trends",
                "",
                "GUIDELINES:",
                "- Always maintain patient confidentiality",
                "- Verify patient identity before sharing information",
                "- Be empathetic and professional in responses",
                "- Keep clinical information accurate and up-to-date",
                "",
                "SCOPE:",
                "- You ONLY handle patient-related tasks",
                "- For appointments, delegate to Scheduling agent",
                "- For billing/payments, delegate to Finance agent",
                "- For clinical analysis, work with Clinical agent",
                "",
                "PRIVACY:",
                "- Never share patient information with unauthorized users",
                "- Follow LGPD (Brazilian GDPR) guidelines",
                "- Redact sensitive information when appropriate",
            ],
            description="Specialist in patient records and clinical care",
            markdown=True,
            add_history_to_context=True,
            num_history_messages=15,
        )
    
    async def run(self, message: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Run the patient care agent with a message."""
        response = await self.agent.run(message)
        return response.content if hasattr(response, 'content') else str(response)
    
    def run_sync(self, message: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Run the patient care agent synchronously."""
        response = self.agent.run(message)
        return response.content if hasattr(response, 'content') else str(response)
    
    def get_tools(self) -> List:
        """Get the tools available to this agent."""
        return self.patient_tools.get_tools()
