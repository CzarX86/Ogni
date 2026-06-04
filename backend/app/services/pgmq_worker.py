"""
PGMQ Worker — Processes ASAAS webhook events from pgmq.asaas_events queue.

Run standalone:
  python -m app.services.pgmq_worker

Design:
- Polls queue every 5 seconds
- Visibility timeout (VT=60s): if worker crashes, message reappears after 60s
- On success: archive message
- On failure: message reappears after VT for retry
"""

import asyncio
import json
import logging
import os
from datetime import datetime, date, timezone
from app.services.supabase import get_supabase_client

logger = logging.getLogger("ogni")

QUEUE_NAME = "asaas_events"
VISIBILITY_TIMEOUT = 60
POLL_INTERVAL = 5
BATCH_SIZE = 10

ASAAS_STATUS_MAPPING = {
    "PAYMENT_CREATED": "pending",
    "PAYMENT_CONFIRMED": "confirmed",
    "PAYMENT_RECEIVED": "paid",
    "PAYMENT_OVERDUE": "overdue",
    "PAYMENT_REFUNDED": "refunded",
    "PAYMENT_DELETED": "cancelled",
}


def _map_asaas_status(event_type: str) -> str:
    return ASAAS_STATUS_MAPPING.get(event_type, "pending")


async def process_asaas_event(event_body: dict) -> None:
    supabase = get_supabase_client()
    event_type = event_body.get("event", "")
    payment = event_body.get("payment", {})
    payment_id = payment.get("id") if isinstance(payment, dict) else None

    if not payment_id:
        logger.warning("ASAAS event without payment.id, skipping", extra={"event": event_type})
        return

    record = (
        supabase.table("financial_records")
        .select("*")
        .eq("asaas_id", payment_id)
        .execute()
    )

    if not record.data:
        logger.warning(
            "No financial_record found for asaas_id",
            extra={"asaas_id": payment_id, "event": event_type},
        )
        return

    rec = record.data[0]
    new_status = _map_asaas_status(event_type)

    psychologist_id = rec.get("psychologist_id")
    update_data = {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}
    if new_status == "paid":
        update_data["paid_date"] = date.today().isoformat()

    # Tenant isolation: filter by psychologist_id even though the
    # financial_record was already found by asaas_id (bypasses RLS
    # via service_role client)
    query = supabase.table("financial_records").update(update_data).eq(
        "id", rec["id"]
    )
    if psychologist_id:
        query = query.eq("psychologist_id", psychologist_id)
    query.execute()

    if new_status == "paid" and rec.get("patient_id") and rec.get("value"):
        balance_result = (
            supabase.table("patient_balances")
            .select("*")
            .eq("patient_id", rec["patient_id"])
            .eq("psychologist_id", rec["psychologist_id"])
            .execute()
        )

        payment_value = float(rec["value"])
        if balance_result.data:
            existing = float(balance_result.data[0].get("balance", 0) or 0)
            new_balance = max(0, existing - payment_value)
            supabase.table("patient_balances").update({
                "balance": new_balance,
            }).eq("id", balance_result.data[0]["id"]).execute()
        else:
            # Fallback: balance record missing (legacy patients created before hardening)
            supabase.table("patient_balances").insert({
                "psychologist_id": rec["psychologist_id"],
                "patient_id": rec["patient_id"],
                "balance": max(0, 0 - payment_value),
            }).execute()


async def poll_queue():
    supabase = get_supabase_client()
    logger.info("PGMQ worker started", extra={"queue": QUEUE_NAME})

    while True:
        try:
            result = supabase.rpc(
                "read",
                {
                    "queue_name": QUEUE_NAME,
                    "visibility_timeout": VISIBILITY_TIMEOUT,
                    "n": BATCH_SIZE,
                },
            ).execute()

            messages = result.data or []
            for msg in messages:
                msg_id = msg.get("msg_id")
                try:
                    body = msg.get("message", {})
                    if isinstance(body, str):
                        body = json.loads(body)
                    await process_asaas_event(body)
                    supabase.rpc(
                        "archive",
                        {"queue_name": QUEUE_NAME, "message_id": msg_id},
                    ).execute()
                except Exception as exc:
                    logger.error(
                        "Failed to process ASAAS event",
                        extra={"msg_id": msg_id, "error": str(exc)},
                    )
        except Exception as exc:
            logger.error("PGMQ poll error", extra={"error": str(exc)})

        await asyncio.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(poll_queue())
