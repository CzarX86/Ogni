from app.services.firebase import firebase_service
from app.models.schemas import AIUsageLog
from datetime import datetime
from typing import Optional
import os
import re

class UsageTrackingService:
    def __init__(self):
        # Sample pricing (should be moved to config)
        self.pricing = {
            "gpt-4o": {"input": 0.005, "output": 0.015}, # per 1k tokens
            "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
        }
        self.usd_to_brl = 5.0 # Simplified conversion
        self.store_full_text = os.getenv("AI_LOG_FULL_TEXT", "0") == "1"
        self.store_preview = os.getenv("AI_LOG_PREVIEW", "1") != "0"

    def _sanitize_text(self, text: str) -> str:
        if not text:
            return ""
        sanitized = text
        sanitized = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[email]", sanitized)
        sanitized = re.sub(r"https?://\S+", "[link]", sanitized)
        sanitized = re.sub(r"\b\d{11,14}\b", "[documento]", sanitized)
        sanitized = re.sub(r"\b\d{8,}\b", "[numero]", sanitized)
        return sanitized

    def _preview(self, text: str, limit: int = 220) -> str:
        if not text:
            return ""
        clean = self._sanitize_text(text).strip().replace("\n", " ")
        return clean if len(clean) <= limit else f"{clean[:limit]}..."

    def log_usage(
        self,
        tenant_id: str,
        agent_name: str,
        function_name: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        provider: str = "openai",
        user_id: Optional[str] = None,
        call_type: Optional[str] = None,
        context_type: Optional[str] = None,
        context_id: Optional[str] = None,
        input_text: Optional[str] = None,
        output_text: Optional[str] = None,
        metadata: Optional[dict] = None
    ):
        total_tokens = input_tokens + output_tokens
        
        # Calculate cost
        model_pricing = self.pricing.get(model, {"input": 0.0, "output": 0.0})
        cost_usd = (input_tokens / 1000 * model_pricing["input"]) + (output_tokens / 1000 * model_pricing["output"])
        cost_brl = cost_usd * self.usd_to_brl
        
        usage_log = AIUsageLog(
            tenant_id=tenant_id,
            user_id=user_id,
            agent_name=agent_name,
            function_name=function_name,
            call_type=call_type,
            context_type=context_type,
            context_id=context_id,
            input_text=input_text if self.store_full_text else None,
            output_text=output_text if self.store_full_text else None,
            input_preview=self._preview(input_text or "") if self.store_preview else None,
            output_preview=self._preview(output_text or "") if self.store_preview else None,
            metadata=metadata,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            estimated_cost_usd=cost_usd,
            estimated_cost_brl=cost_brl
        )
        
        # Persist using the same id from the model so downstream references
        # (e.g., usage_log.id) can safely update this exact document.
        firebase_service.db.collection("ai_usage_logs").document(usage_log.id).set(
            usage_log.model_dump()
        )
        return usage_log

# Singleton instance
usage_tracker = UsageTrackingService()
