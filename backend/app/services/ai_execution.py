from __future__ import annotations

import asyncio
import os
import time
from typing import Any, Awaitable, Callable, TypeVar

T = TypeVar("T")


def _env_int(name: str, default: int, minimum: int = 1) -> int:
    raw = os.getenv(name, str(default))
    try:
        value = int(str(raw).strip())
    except Exception:
        value = default
    return max(value, minimum)


def _env_float(name: str, default: float, minimum: float = 0.0) -> float:
    raw = os.getenv(name, str(default))
    try:
        value = float(str(raw).strip())
    except Exception:
        value = default
    return max(value, minimum)


class AIExecutionDeadlineError(RuntimeError):
    def __init__(self, operation: str, deadline_seconds: int, attempts: int):
        self.operation = operation
        self.deadline_seconds = deadline_seconds
        self.attempts = attempts
        super().__init__(
            f"Nao foi possivel executar '{operation}' dentro do prazo de {deadline_seconds}s "
            f"(tentativas realizadas: {attempts})."
        )


class AIExecutionAttemptsExhaustedError(RuntimeError):
    def __init__(self, operation: str, attempts: int):
        self.operation = operation
        self.attempts = attempts
        super().__init__(
            f"Nao foi possivel executar '{operation}' apos {attempts} tentativa(s)."
        )


async def run_with_deadline(
    *,
    operation: str,
    call: Callable[[], Awaitable[T]],
    max_attempts: int | None = None,
    deadline_seconds: int | None = None,
    retry_backoff_seconds: float | None = None,
) -> T:
    attempts_limit = max_attempts or _env_int("AI_EXECUTION_MAX_ATTEMPTS", 2)
    deadline_limit_seconds = deadline_seconds or _env_int("AI_EXECUTION_DEADLINE_SECONDS", 90)
    backoff = retry_backoff_seconds if retry_backoff_seconds is not None else _env_float(
        "AI_EXECUTION_RETRY_BACKOFF_SECONDS",
        0.8,
        0.0,
    )

    deadline_at = time.monotonic() + float(deadline_limit_seconds)
    attempts_done = 0

    for attempt in range(1, attempts_limit + 1):
        attempts_done = attempt
        remaining = deadline_at - time.monotonic()
        if remaining <= 0:
            raise AIExecutionDeadlineError(operation, deadline_limit_seconds, attempts_done - 1)

        try:
            return await asyncio.wait_for(call(), timeout=remaining)
        except asyncio.TimeoutError as exc:
            raise AIExecutionDeadlineError(operation, deadline_limit_seconds, attempts_done) from exc
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            if attempt >= attempts_limit:
                raise AIExecutionAttemptsExhaustedError(operation, attempts_done) from exc
            sleep_seconds = min(backoff * attempt, max(deadline_at - time.monotonic() - 0.05, 0.0))
            if sleep_seconds > 0:
                await asyncio.sleep(sleep_seconds)

    raise AIExecutionAttemptsExhaustedError(operation, attempts_done)


async def run_sync_with_deadline(
    *,
    operation: str,
    fn: Callable[..., T],
    args: tuple[Any, ...] | None = None,
    kwargs: dict[str, Any] | None = None,
    max_attempts: int | None = None,
    deadline_seconds: int | None = None,
    retry_backoff_seconds: float | None = None,
) -> T:
    args = args or ()
    kwargs = kwargs or {}
    return await run_with_deadline(
        operation=operation,
        call=lambda: asyncio.to_thread(fn, *args, **kwargs),
        max_attempts=max_attempts,
        deadline_seconds=deadline_seconds,
        retry_backoff_seconds=retry_backoff_seconds,
    )
