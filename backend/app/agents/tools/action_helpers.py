from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.models.schemas import AgentActionPlan, AgentActionResult, AgentActionCriticality


def build_action_plan(
    *,
    action_type: str,
    criticality: str = AgentActionCriticality.BLOCKING,
    idempotency_key: Optional[str] = None,
    depends_on: Optional[list[str]] = None,
    payload: Optional[Dict[str, Any]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> AgentActionPlan:
    return AgentActionPlan(
        type=action_type,
        criticality=criticality,
        idempotency_key=idempotency_key,
        depends_on=depends_on or [],
        payload=payload or {},
        metadata=metadata or {},
    )


def build_action_result(
    *,
    plan: AgentActionPlan,
    ok: bool,
    status: str,
    data: Optional[Dict[str, Any]] = None,
    error: Optional[str] = None,
    queued_retry: bool = False,
) -> AgentActionResult:
    now = datetime.now(timezone.utc)
    return AgentActionResult(
        action_id=plan.action_id,
        type=plan.type,
        status=status,
        ok=ok,
        queued_retry=queued_retry,
        error=error,
        data=data or {},
        started_at=now,
        completed_at=now,
    )


def build_action_envelope(
    *,
    plan: AgentActionPlan,
    result: AgentActionResult,
    message: Optional[str] = None,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "action_plan": plan.model_dump(),
        "action_result": result.model_dump(),
    }
    if message:
        payload["message"] = message
    return payload
