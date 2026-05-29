from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Dict, Tuple
import logging
import threading


class RateLimitExceeded(Exception):
    def __init__(self, retry_after_seconds: int, message: str):
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


# In-memory rate limiter (replaces Firestore-based implementation)
# WARNING: This state is lost on server restart and does not work across
# multiple instances (horizontal scaling). After restart, rate limits reset,
# allowing an attacker to bypass per-hour limits by timing requests around
# restarts. For production with multiple workers, switch to PostgreSQL-based
# rate limiting or Redis.
logger = logging.getLogger("psicosecretary")
logger.warning(
    "Rate limiter is in-memory only. State is lost on restart and does not "
    "scale across multiple instances. Consider using PostgreSQL or Redis for "
    "production deployments."
)

_cache: Dict[str, Tuple[int, datetime, int]] = {}  # key -> (count, window_end, window_seconds)
_cache_lock = threading.Lock()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _window_start(now: datetime, window_seconds: int) -> datetime:
    bucket = int(now.timestamp()) // max(window_seconds, 1)
    return datetime.fromtimestamp(bucket * window_seconds, tz=timezone.utc)


def enforce_rate_limit(scope: str, key: str, limit: int, window_seconds: int) -> Tuple[int, int]:
    """
    Increments the scoped counter and raises if limit is exceeded.

    Uses an in-memory dict with TTL-based window management.
    Returns (count, retry_after_seconds).
    """
    if limit <= 0:
        return 0, 0

    now = _utc_now()
    start = _window_start(now, window_seconds)
    end = start + timedelta(seconds=window_seconds)
    cache_key = f"{scope}:{key}:{int(start.timestamp())}"

    with _cache_lock:
        count, window_end, stored_window = _cache.get(cache_key, (0, end, window_seconds))

        # If window has expired, reset
        if now >= window_end:
            count = 0
            window_end = end

        count += 1
        _cache[cache_key] = (count, window_end, window_seconds)

    retry_after = max(int((window_end - now).total_seconds()), 1)
    if count > limit:
        raise RateLimitExceeded(retry_after, f"Rate limit exceeded for scope={scope}")

    return count, retry_after
