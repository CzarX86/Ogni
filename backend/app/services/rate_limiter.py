from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Tuple

from firebase_admin import firestore as admin_firestore

from app.services.firebase import get_firestore_client


class RateLimitExceeded(Exception):
    def __init__(self, retry_after_seconds: int, message: str):
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _window_start(now: datetime, window_seconds: int) -> datetime:
    bucket = int(now.timestamp()) // max(window_seconds, 1)
    return datetime.fromtimestamp(bucket * window_seconds, tz=timezone.utc)


def enforce_rate_limit(scope: str, key: str, limit: int, window_seconds: int) -> Tuple[int, int]:
    """
    Increments the scoped counter and raises if limit is exceeded.

    Returns (count, retry_after_seconds).
    """
    if limit <= 0:
        return 0, 0

    db = get_firestore_client()
    now = _utc_now()
    start = _window_start(now, window_seconds)
    end = start + timedelta(seconds=window_seconds)
    doc_id = f"{scope}:{key}:{int(start.timestamp())}"
    ref = db.collection("rate_limit_counters").document(doc_id)

    @admin_firestore.transactional
    def _txn(transaction):
        snap = ref.get(transaction=transaction)
        if snap.exists:
            data = snap.to_dict() or {}
            count = int(data.get("count", 0)) + 1
            transaction.update(ref, {"count": count, "updated_at": now})
        else:
            count = 1
            transaction.set(
                ref,
                {
                    "id": doc_id,
                    "scope": scope,
                    "key": key,
                    "count": count,
                    "window_start": start,
                    "window_end": end,
                    "created_at": now,
                    "updated_at": now,
                },
            )
        return count

    count = _txn(db.transaction())
    retry_after = max(int((end - now).total_seconds()), 1)
    if count > limit:
        raise RateLimitExceeded(retry_after, f"Rate limit exceeded for scope={scope}")

    return count, retry_after
