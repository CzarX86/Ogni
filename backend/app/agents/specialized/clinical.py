"""Clinical Agent Module

Specialized agent for clinical AI operations and knowledge.
"""
from typing import Optional, Dict, Any
from agno.agent import Agent
from app.agents.tools.knowledge import ClinicalKnowledgeTools
from app.services.ai_model_factory import create_ai_model
from app.services.clinical_ai import ClinicalAI
from app.services.agno_knowledge import AgnoKnowledgeService


class ClinicalAgent:
    """Agent specialized in clinical operations and knowledge."""
    
    def __init__(self, tenant_id: str, model_id: Optional[str] = None):
        self.tenant_id = tenant_id
        self.model_id = model_id or "gpt-4o"  # Use more capable model for clinical
        
        # Initialize tools
        self.knowledge_tools = ClinicalKnowledgeTools(tenant_id)
        self.clinical_ai = ClinicalAI(tenant_id)
        self.knowledge_service = AgnoKnowledgeService(tenant_id)
        
        # Create model
        self.model = create_ai_model(
            model_id=self.model_id,
            provider="openai",
            raise_on_missing_key=True,
        )
        
        # Create specialized agent
        self.agent = Agent(
            name="ClinicalSpecialist",
            model=self.model,
            tools=self.knowledge_tools.get_tools(),
            instructions=[
                "You are a clinical specialist assistant for a psychology practice.",
                "Your role is to provide clinical insights and support.",
                "",
                "CAPABILITIES:",
                "- Search clinical knowledge base",
                "- Generate pre-consultation reports",
                "- Analyze patient treatment trends",
                "- Provide evidence-based suggestions",
                "- Support clinical decision-making",
                "",
                "GUIDELINES:",
                "- Always maintain professional clinical tone",
                "- Base recommendations on evidence when possible",
                "- Acknowledge limitations of AI in clinical settings",
                "- Encourage professional judgment",
                "",
                "SCOPE:",
                "- You ONLY handle clinical tasks",
                "- For appointments, delegate to Scheduling agent",
                "- For patient records, delegate to PatientCare agent",
                "- For billing, delegate to Finance agent",
                "",
                "ETHICS:",
                "- Never diagnose - only provide information",
                "- Always recommend professional consultation",
                "- Maintain patient confidentiality",
                "- Follow clinical best practices",
            ],
            description="Specialist in clinical knowledge and AI-assisted care",
            markdown=True,
            add_history_to_context=True,
            num_history_messages=20,
        )
    
    async def run(self, message: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Run the clinical agent with a message."""
        response = await self.agent.run(message)
        return response.content if hasattr(response, 'content') else str(response)
    
    def run_sync(self, message: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Run the clinical agent synchronously."""
        response = self.agent.run(message)
        return response.content if hasattr(response, 'content') else str(response)
    
    def search_knowledge(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search clinical knowledge base using Agno Knowledge."""
        return self.knowledge_service.search(query, top_k=top_k)
    
    def get_tools(self) -> List:
        """Get the tools available to this agent."""
        return self.knowledge_tools.get_tools()
    
    async def generate_pre_report(self, patient_id: str, appointment_id: str) -> Dict[str, Any]:
        """Generate a pre-consultation report."""
        return await self.clinical_ai.generate_pre_report(patient_id, appointment_id)
