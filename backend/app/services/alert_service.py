from __future__ import annotations

import logging
import os
from typing import Any, Dict

import httpx

logger = logging.getLogger("psicosecretary")


async def send_ops_alert(event_type: str, payload: Dict[str, Any]) -> None:
    """Best-effort ops alert (webhook)."""
    url = (os.getenv("OPS_ALERT_WEBHOOK_URL") or "").strip()
    if not url:
        return

    body = {
        "source": "psicosecretary-backend",
        "event_type": event_type,
        "payload": payload,
    }
    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            await client.post(url, json=body)
    except Exception as exc:  # pragma: no cover - best effort
        logger.warning("Failed to send ops alert: %s", exc)
