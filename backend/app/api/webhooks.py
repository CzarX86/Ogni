from __future__ import annotations

import hashlib
import hmac
import json
import os
from typing import Any, Dict

from fastapi import APIRouter, Header, HTTPException, Request

from app.services.whatsapp_dispatcher import whatsapp_dispatcher

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


def _verify_signature(raw: bytes, signature: str) -> bool:
    secret = (os.getenv("EVOLUTION_WEBHOOK_SECRET") or "").strip()
    if not secret:
        return True
    if not signature:
        return False

    expected = hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
    candidate = signature.strip().lower().removeprefix("sha256=")
    return hmac.compare_digest(expected, candidate)


@router.post("/evolution")
async def evolution_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
    x_evolution_signature: str | None = Header(default=None),
):
    raw = await request.body()
    signature = x_hub_signature_256 or x_evolution_signature or ""
    if not _verify_signature(raw, signature):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    try:
        payload: Dict[str, Any] = json.loads(raw.decode("utf-8")) if raw else {}
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    stored, updated = whatsapp_dispatcher.process_webhook_event(payload)
    return {
        "ok": True,
        "stored_events": stored,
        "updated_messages": updated,
    }
