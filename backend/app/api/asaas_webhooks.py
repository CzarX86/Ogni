import logging
import os
from fastapi import APIRouter, HTTPException, Request
from app.services.supabase import get_supabase_client

logger = logging.getLogger("psicosecretary")

router = APIRouter(prefix="/asaas", tags=["asaas-webhooks"])


@router.post("/webhook")
async def receive_asaas_webhook(request: Request):
    token = request.headers.get("asaas-access-token", "")
    expected = os.getenv("ASAAS_WEBHOOK_TOKEN", "")

    if not expected:
        return {"status": "ok", "note": "webhook token not configured"}

    if token != expected:
        raise HTTPException(status_code=401, detail="Token invalido")

    body = await request.json()
    event_id = body.get("id")
    if not event_id:
        raise HTTPException(status_code=400, detail="event_id ausente no payload")

    supabase = get_supabase_client()

    try:
        supabase.rpc(
            "send",
            {
                "queue_name": "asaas_events",
                "message": body,
                "sleep_seconds": 0,
            },
        ).execute()
    except Exception:
        logger.warning(
            "PGMQ send failed — queue may not be available",
            extra={"event_id": event_id},
        )

    return {"status": "ok"}
