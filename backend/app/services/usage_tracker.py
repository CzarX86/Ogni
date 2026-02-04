from app.services.firebase import firebase_service
from app.models.schemas import AIUsageLog
from datetime import datetime
import os

class UsageTrackingService:
    def __init__(self):
        # Sample pricing (should be moved to config)
        self.pricing = {
            "gpt-4o": {"input": 0.005, "output": 0.015}, # per 1k tokens
            "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
        }
        self.usd_to_brl = 5.0 # Simplified conversion

    def log_usage(self, tenant_id: str, agent_name: str, function_name: str, model: str, input_tokens: int, output_tokens: int, provider: str = "openai"):
        total_tokens = input_tokens + output_tokens
        
        # Calculate cost
        model_pricing = self.pricing.get(model, {"input": 0.0, "output": 0.0})
        cost_usd = (input_tokens / 1000 * model_pricing["input"]) + (output_tokens / 1000 * model_pricing["output"])
        cost_brl = cost_usd * self.usd_to_brl
        
        usage_log = AIUsageLog(
            tenant_id=tenant_id,
            agent_name=agent_name,
            function_name=function_name,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            estimated_cost_usd=cost_usd,
            estimated_cost_brl=cost_brl
        )
        
        firebase_service.create("ai_usage_logs", usage_log)
        return usage_log

# Singleton instance
usage_tracker = UsageTrackingService()
