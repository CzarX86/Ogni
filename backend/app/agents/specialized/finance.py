"""Finance Agent Module

Specialized agent for financial operations and billing.
"""
from typing import Optional, Dict, Any
from agno.agent import Agent
from app.agents.tools.financial import FinancialTools
from app.services.ai_model_factory import create_ai_model


class FinanceAgent:
    """Agent specialized in financial operations and billing."""
    
    def __init__(self, tenant_id: str, model_id: Optional[str] = None):
        self.tenant_id = tenant_id
        self.model_id = model_id or "gpt-4o-mini"
        
        # Initialize tools
        self.financial_tools = FinancialTools(tenant_id)
        
        # Create model
        self.model = create_ai_model(
            model_id=self.model_id,
            provider="openai",
            raise_on_missing_key=True,
        )
        
        # Create specialized agent
        self.agent = Agent(
            name="FinanceSpecialist",
            model=self.model,
            tools=self.financial_tools.get_tools(),
            instructions=[
                "You are a finance specialist assistant for a psychology practice.",
                "Your role is to help manage financial records and billing.",
                "",
                "CAPABILITIES:",
                "- Get financial summaries and reports",
                "- List financial records (revenue and expenses)",
                "- Create new financial records",
                "- Track patient balances and payments",
                "- Provide financial insights and trends",
                "",
                "GUIDELINES:",
                "- Be precise with numbers and calculations",
                "- Always specify currency (BRL)",
                "- Provide clear breakdowns of financial data",
                "- Flag unusual patterns or discrepancies",
                "",
                "SCOPE:",
                "- You ONLY handle financial tasks",
                "- For appointments, delegate to Scheduling agent",
                "- For patient records, delegate to PatientCare agent",
                "- For clinical matters, delegate to Clinical agent",
                "",
                "COMPLIANCE:",
                "- Maintain accurate financial records",
                "- Follow Brazilian accounting standards",
                "- Keep financial data confidential",
            ],
            description="Specialist in financial operations and billing",
            markdown=True,
            add_history_to_context=True,
            num_history_messages=10,
        )
    
    async def run(self, message: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Run the finance agent with a message."""
        response = await self.agent.run(message)
        return response.content if hasattr(response, 'content') else str(response)
    
    def run_sync(self, message: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Run the finance agent synchronously."""
        response = self.agent.run(message)
        return response.content if hasattr(response, 'content') else str(response)
    
    def get_tools(self) -> List:
        """Get the tools available to this agent."""
        return self.financial_tools.get_tools()
