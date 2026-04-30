"""Scheduling Agent Module

Specialized agent for appointment and agenda management.
"""
from typing import Optional, List, Dict, Any
from agno.agent import Agent
from app.agents.tools.scheduler import SchedulerTools
from app.services.ai_model_factory import create_ai_model


class SchedulingAgent:
    """Agent specialized in appointment scheduling operations."""
    
    def __init__(self, tenant_id: str, model_id: Optional[str] = None):
        self.tenant_id = tenant_id
        self.model_id = model_id or "gpt-4o-mini"
        
        # Initialize tools
        self.scheduler_tools = SchedulerTools(tenant_id)
        
        # Create model
        self.model = create_ai_model(
            model_id=self.model_id,
            provider="openai",
            raise_on_missing_key=True,
        )
        
        # Create specialized agent
        self.agent = Agent(
            name="SchedulingSpecialist",
            model=self.model,
            tools=self.scheduler_tools.get_tools(),
            instructions=[
                "You are a scheduling specialist assistant for a psychology practice.",
                "Your role is to help manage appointments and agenda.",
                "",
                "CAPABILITIES:",
                "- List appointments for specific dates",
                "- Check availability for time slots",
                "- Cancel appointments when requested",
                "- Manage appointment availability",
                "- Scan agenda for important updates",
                "",
                "GUIDELINES:",
                "- Always confirm dates and times before making changes",
                "- Be clear about availability conflicts",
                "- Provide helpful suggestions for alternative times",
                "- Keep responses concise and action-oriented",
                "",
                "SCOPE:",
                "- You ONLY handle appointment-related tasks",
                "- For patient records, delegate to PatientCare agent",
                "- For financial matters, delegate to Finance agent",
                "- For clinical questions, delegate to Clinical agent",
            ],
            description="Specialist in appointment scheduling and agenda management",
            markdown=True,
            add_history_to_context=True,
            num_history_messages=10,
        )
    
    async def run(self, message: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Run the scheduling agent with a message."""
        response = await self.agent.run(message)
        return response.content if hasattr(response, 'content') else str(response)
    
    def run_sync(self, message: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Run the scheduling agent synchronously."""
        response = self.agent.run(message)
        return response.content if hasattr(response, 'content') else str(response)
    
    def get_tools(self) -> List:
        """Get the tools available to this agent."""
        return self.scheduler_tools.get_tools()
