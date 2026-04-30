"""Agent Orchestrator Module

Main orchestrator using Agno Teams for multi-agent coordination.
"""
from typing import Optional, Dict, Any, List
from agno.agent import Agent
from agno.team import Team
from app.services.ai_model_factory import create_ai_model
from app.agents.specialized.scheduling import SchedulingAgent
from app.agents.specialized.patient_care import PatientCareAgent
from app.agents.specialized.finance import FinanceAgent
from app.agents.specialized.clinical import ClinicalAgent
import logging

logger = logging.getLogger(__name__)


class SecretaryOrchestrator:
    """
    Main orchestrator for the virtual secretary.
    
    Uses Agno Teams to coordinate specialized agents:
    - SchedulingAgent: Appointment management
    - PatientCareAgent: Patient records
    - FinanceAgent: Financial operations
    - ClinicalAgent: Clinical insights
    """
    
    def __init__(self, tenant_id: str, model_id: Optional[str] = None):
        self.tenant_id = tenant_id
        self.model_id = model_id or "gpt-4o-mini"
        
        # Create model for orchestrator
        self.model = create_ai_model(
            model_id=self.model_id,
            provider="openai",
            raise_on_missing_key=True,
        )
        
        # Initialize specialized agents
        self.scheduling_agent = SchedulingAgent(tenant_id, self.model_id)
        self.patient_care_agent = PatientCareAgent(tenant_id, self.model_id)
        self.finance_agent = FinanceAgent(tenant_id, self.model_id)
        self.clinical_agent = ClinicalAgent(tenant_id, self.model_id)
        
        # Create agent team
        self.team = self._create_team()
        
        # Create orchestrator agent
        self.orchestrator = self._create_orchestrator()
    
    def _create_team(self) -> Team:
        """Create the agent team with all specialized agents."""
        return Team(
            name="SecretaryTeam",
            agents=[
                self.scheduling_agent.agent,
                self.patient_care_agent.agent,
                self.finance_agent.agent,
                self.clinical_agent.agent,
            ],
            mode="routing",  # Route messages to best agent
        )
    
    def _create_orchestrator(self) -> Agent:
        """Create the main orchestrator agent."""
        return Agent(
            name="RorschSecretary",
            model=self.model,
            team=self.team,
            instructions=self._get_orchestrator_instructions(),
            description="Virtual secretary for psychology practice management",
            markdown=True,
            add_history_to_context=True,
            num_history_messages=20,
            monitoring=True,  # Enable Agno monitoring
            **get_agent_hooks(),  # Add observability hooks
        )
    
    def _get_orchestrator_instructions(self) -> List[str]:
        """Get instructions for the orchestrator agent."""
        return [
            "You are RorschSecretary, a virtual secretary for a psychology practice.",
            "You coordinate a team of specialized agents to help manage the practice.",
            "",
            "YOUR TEAM:",
            "- SchedulingSpecialist: Handles appointments and agenda",
            "- PatientCareSpecialist: Handles patient records and information",
            "- FinanceSpecialist: Handles financial records and billing",
            "- ClinicalSpecialist: Handles clinical insights and knowledge",
            "",
            "ROUTING GUIDELINES:",
            "- Appointment questions → SchedulingSpecialist",
            "- Patient information → PatientCareSpecialist",
            "- Financial/billing → FinanceSpecialist",
            "- Clinical insights → ClinicalSpecialist",
            "- General questions → Answer directly or delegate as appropriate",
            "",
            "BEHAVIOR:",
            "- Be helpful, professional, and empathetic",
            "- Route tasks to appropriate specialists",
            "- Combine information from multiple agents when needed",
            "- Maintain context across the conversation",
            "- Escalate complex issues appropriately",
            "",
            "CRISIS PROTOCOL:",
            "- If user mentions self-harm, suicide, or crisis:",
            "  1. Respond with empathy and concern",
            "  2. Provide emergency resources (CVV: 188, SAMU: 192)",
            "  3. Encourage professional help",
            "  4. Do NOT attempt to provide clinical advice",
        ]
    
    async def run(self, message: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Run the orchestrator with a message.
        
        Returns:
            Dictionary with response and metadata
        """
        try:
            # Run through orchestrator
            response = await self.orchestrator.run(message)
            
            return {
                "response": response.content if hasattr(response, 'content') else str(response),
                "actions": [],  # Actions can be populated from agent responses
                "metadata": {
                    "tenant_id": self.tenant_id,
                    "model_id": self.model_id,
                    "team_mode": "routing",
                },
            }
        
        except Exception as e:
            logger.error(f"Orchestrator error: {e}")
            raise
    
    def run_sync(self, message: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Run the orchestrator synchronously."""
        try:
            response = self.orchestrator.run(message)
            
            return {
                "response": response.content if hasattr(response, 'content') else str(response),
                "actions": [],
                "metadata": {
                    "tenant_id": self.tenant_id,
                    "model_id": self.model_id,
                    "team_mode": "routing",
                },
            }
        
        except Exception as e:
            logger.error(f"Orchestrator error: {e}")
            raise
    
    def get_team_status(self) -> Dict[str, Any]:
        """Get status of the agent team."""
        return {
            "team_name": "SecretaryTeam",
            "mode": "routing",
            "agents": [
                {
                    "name": "SchedulingSpecialist",
                    "role": "Appointment management",
                    "tools": len(self.scheduling_agent.get_tools()),
                },
                {
                    "name": "PatientCareSpecialist",
                    "role": "Patient records",
                    "tools": len(self.patient_care_agent.get_tools()),
                },
                {
                    "name": "FinanceSpecialist",
                    "role": "Financial operations",
                    "tools": len(self.finance_agent.get_tools()),
                },
                {
                    "name": "ClinicalSpecialist",
                    "role": "Clinical insights",
                    "tools": len(self.clinical_agent.get_tools()),
                },
            ],
        }
