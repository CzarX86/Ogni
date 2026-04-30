"""AI Models Module"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from .base import BaseIDModel


class HLApprovalStatus:
    """Human-in-the-loop approval status constants."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


class AIUsageLog(BaseIDModel):
    """AI usage log entry."""
    tenant_id: str
    user_id: Optional[str] = None
    agent_name: str
    function_name: str
    call_type: Optional[str] = None
    context_type: Optional[str] = None
    context_id: Optional[str] = None
    input_text: Optional[str] = None
    output_text: Optional[str] = None
    input_preview: Optional[str] = None
    output_preview: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    estimated_cost_brl: float = 0.0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AIToolCall(BaseIDModel):
    """AI tool call log entry."""
    tenant_id: str
    user_id: Optional[str] = None
    agent_name: str
    tool_name: str
    tool_args_preview: Optional[str] = None
    result_preview: Optional[str] = None
    duration_ms: float = 0.0
    success: bool = True
    error_message: Optional[str] = None
    trace_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class HLApprovalTask(BaseIDModel):
    """Human-in-the-loop approval task."""
    tenant_id: str
    requester_id: str
    approval_type: str
    status: str = "pending"
    source_agent: Optional[str] = None
    context_type: Optional[str] = None
    context_id: Optional[str] = None
    payload: Dict[str, Any] = Field(default_factory=dict)
    decision: Optional[str] = None
    decision_note: Optional[str] = None
    decided_at: Optional[datetime] = None
    decided_by: Optional[str] = None
    expires_at: Optional[datetime] = None
