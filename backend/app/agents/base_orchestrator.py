import asyncio
import inspect
import time
from typing import Any, Callable, Optional

from app.agents.models import AgentDelegationResult, AgentOrchestrationResult


class BaseOrchestrator:
    """
    Base helper for multi-agent orchestration.
    Supports sync/async delegation with timeout and structured results.
    """

    def __init__(self, *, name: str, timeout_seconds: float = 30.0):
        self.name = name
        self.timeout_seconds = timeout_seconds

    async def delegate(
        self,
        *,
        task_name: str,
        target_name: str,
        call: Callable[..., Any],
        args: tuple[Any, ...] = (),
        kwargs: Optional[dict[str, Any]] = None,
        timeout_seconds: Optional[float] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> AgentDelegationResult:
        kwargs = kwargs or {}
        metadata = metadata or {}
        effective_timeout = float(timeout_seconds or self.timeout_seconds)

        started = time.perf_counter()
        try:
            result = await asyncio.wait_for(
                self._call_any(call=call, args=args, kwargs=kwargs),
                timeout=effective_timeout,
            )
            return AgentDelegationResult(
                agent_name=target_name,
                task_name=task_name,
                ok=True,
                output=result,
                duration_ms=(time.perf_counter() - started) * 1000,
                metadata=metadata,
            )
        except Exception as exc:
            return AgentDelegationResult(
                agent_name=target_name,
                task_name=task_name,
                ok=False,
                error=str(exc),
                duration_ms=(time.perf_counter() - started) * 1000,
                metadata=metadata,
            )

    async def orchestrate(self, delegations: list[AgentDelegationResult], output: Any = None) -> AgentOrchestrationResult:
        ok = all(item.ok for item in delegations)
        return AgentOrchestrationResult(ok=ok, output=output, delegations=delegations)

    async def _call_any(self, *, call: Callable[..., Any], args: tuple[Any, ...], kwargs: dict[str, Any]) -> Any:
        if inspect.iscoroutinefunction(call):
            return await call(*args, **kwargs)

        maybe_coro = call(*args, **kwargs)
        if inspect.isawaitable(maybe_coro):
            return await maybe_coro
        return maybe_coro
