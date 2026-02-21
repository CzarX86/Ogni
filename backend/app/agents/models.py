from typing import Any, Dict, Optional
from datetime import datetime, timezone
from pydantic import BaseModel, Field


class AgentDelegationResult(BaseModel):
    agent_name: str
    task_name: str
    ok: bool = True
    output: Any = None
    error: Optional[str] = None
    duration_ms: float = 0.0
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AgentOrchestrationResult(BaseModel):
    ok: bool = True
    output: Any = None
    approval_needed: bool = False
    approval_task_id: Optional[str] = None
    delegations: list[AgentDelegationResult] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
