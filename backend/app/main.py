from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import logging
import json
import time
import os
from dotenv import load_dotenv
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

# Load environment variables from .env file
load_dotenv()

from app.api.patients import router as patient_router
from app.api.appointments import router as appointment_router
from app.api.psychologists import router as psychologist_router
from app.api.finance import router as finance_router
from app.api.finance.records import router as finance_records_router
from app.api.finance.recurring import router as finance_recurring_router
from app.api.finance.accountant import router as finance_accountant_router
from app.api.finance.mock import router as finance_mock_router
from app.api.chat import router as chat_router
from app.api.whatsapp import router as whatsapp_router
from app.api.billing import router as billing_router
from app.api.asaas_webhooks import router as asaas_webhooks_router
from app.api.auth_public import router as auth_public_router

# === DORMANT API modules (disabled 2026-05-30 — see .planning/notes/system-module-inventory.md) ===
# from app.api.usage import router as usage_router
# from app.api.attendance import router as attendance_router
# from app.api.invitations import router as invitations_router
# from app.api.feedback import router as feedback_router
# from app.api.ai import router as ai_router
# from app.api.clinical_ai import router as clinical_ai_router
# from app.api.admin.subscriptions import router as admin_subscriptions_router
# from app.api.admin.accountants import router as admin_accountants_router
# from app.api.admin.prompts import router as admin_prompts_router
# from app.api.admin.onboarding import router as admin_onboarding_router
# from app.api.admin.billing import router as admin_billing_router
# from app.api.admin.features import router as admin_features_router
# from app.api.admin.ai_pricing import router as admin_ai_pricing_router
# from app.api.admin.branding import router as admin_branding_router
# from app.api.admin.agentos import router as admin_agentos_router
# from app.api.admin.overview import router as admin_overview_router
# from app.api.admin.psychologists_support import router as admin_psychologists_support_router
# from app.api.admin.approvals import router as admin_approvals_router
# from app.api.admin.ai_tool_calls import router as admin_ai_tool_calls_router
from app.api.admin import router as admin_router
# from app.api.accountants_public import router as accountants_public_router

from app.config.env_registry import ENV_REGISTRY
from app.services.health_check import get_health_check_service
from app.services.supabase import get_supabase_client
from app.services.whatsapp_dispatcher import whatsapp_dispatcher


def _validate_critical_env_vars() -> None:
    """Fail fast at startup if critical environment variables are missing."""
    missing = []
    for var in ENV_REGISTRY:
        if not var.required:
            continue
        value = os.getenv(var.key)
        if value is None or value.strip() == "" or value.strip().startswith("<"):
            missing.append(f"  {var.key}: {var.description}")

    if missing:
        msg = (
            "\n"
            "============================================================\n"
            " CRITICAL ENVIRONMENT VARIABLES MISSING\n"
            "============================================================\n"
            + "\n".join(missing) + "\n"
            "============================================================\n"
            "Copy backend/.env.example to backend/.env and fill in the values.\n"
            "Run: cp backend/.env.example backend/.env\n"
            "============================================================\n"
        )
        logging.getLogger("ogni").error(msg)
        raise SystemExit(msg)


_validate_critical_env_vars()

# Scheduler para tarefas automáticas
scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start/stop background scheduler within the uvicorn event loop."""
    if jobs_registered:
        scheduler.start()
        logger.info("Background scheduler started.")
    else:
        logger.info("Background scheduler disabled (no jobs registered).")
    yield
    if scheduler.running:
        scheduler.shutdown(wait=False)


app = FastAPI(title="RorschApp API", version="0.1.0", lifespan=lifespan)

# Structured logging
logger = logging.getLogger("psicosecretary")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)


async def process_whatsapp_retry_queue_job():
    try:
        limit = max(1, int(os.getenv("WHATSAPP_OUTBOX_RETRY_BATCH_SIZE", "30")))
        summary = await whatsapp_dispatcher.process_retry_queue(limit=limit)
        if summary.get("processed", 0) > 0 or summary.get("dead_letter", 0) > 0:
            logger.info(json.dumps({"job": "whatsapp_retry_queue", **summary}))
    except Exception as exc:
        logger.error(f"Failed to process WhatsApp retry queue: {exc}")


async def check_whatsapp_reminders():
    """
    APScheduler job: verifica appointments com lembretes pendentes a cada 15 min.
    Enfileira lembretes no whatsapp_outbox se toggles permitirem.
    """
    from datetime import datetime, timedelta, timezone
    from app.services.supabase import get_supabase_client
    from app.services.placeholder_engine import substitute_placeholders, build_message_context

    supabase = get_supabase_client()
    now = datetime.now(timezone.utc)

    # tolerance_minutes reserved for future config-driven window tuning.
    # Current implementation uses fixed ±0.5 hour windows via timedelta.
    reminders_config = [
        {"event_type": "lembrete_24h", "hours_before": 24, "tolerance_minutes": 15},
        {"event_type": "lembrete_1h", "hours_before": 1, "tolerance_minutes": 5},
    ]

    for reminder in reminders_config:
        window_start = now + timedelta(hours=reminder["hours_before"] - 0.5)
        window_end = now + timedelta(hours=reminder["hours_before"] + 0.5)

        # Pitfall 3 mitigation: filter start_time >= now() to avoid backfill
        if window_start < now:
            window_start = now

        appointments = supabase.table("appointments").select(
            "*, patient:patients(*), psychologist:psychologists!inner(id, name, settings)"
        ).gte("start_time", window_start.isoformat()).lte(
            "start_time", window_end.isoformat()
        ).in_("status", ["agendado", "confirmado"]).execute()

        for apt in appointments.data or []:
            try:
                # Check patient data
                patient = apt.get("patient") or {}
                if not patient.get("phone"):
                    continue
                if not patient.get("whatsapp_notifications_enabled", True):
                    continue

                # Check global toggle
                psychologist = apt.get("psychologist") or {}
                settings = psychologist.get("settings") or {}
                whatsapp_settings = settings.get("whatsapp", {}) if isinstance(settings.get("whatsapp"), dict) else {}

                reminder_key = f"reminders_{reminder['event_type'].split('_', 1)[1]}_enabled"
                if not whatsapp_settings.get(reminder_key, True):
                    continue

                # Idempotency check
                idempotency_key = f"reminder_{reminder['event_type']}_{apt['id']}"
                existing = supabase.table("whatsapp_outbox").select("id").eq(
                    "idempotency_key", idempotency_key
                ).execute()
                if existing.data:
                    continue

                # Get template
                template = supabase.table("message_templates").select("body").eq(
                    "psychologist_id", apt["psychologist_id"]
                ).eq("event_type", reminder["event_type"]).eq("is_active", True).execute()
                if not template.data:
                    continue

                # Substitute placeholders
                context = build_message_context(
                    apt, patient,
                    {"name": psychologist.get("name", "")}
                )
                body = substitute_placeholders(template.data[0]["body"], context)

                # Enqueue with immediate retry eligibility
                supabase.table("whatsapp_outbox").upsert({
                    "idempotency_key": idempotency_key,
                    "psychologist_id": apt["psychologist_id"],
                    "patient_id": patient["id"],
                    "instance_name": f"tenant_{apt['psychologist_id']}",
                    "number": patient["phone"],
                    "body": body,
                    "status": "pending",
                    "context_type": reminder["event_type"],
                    "context_id": apt["id"],
                    "attempts": 0,
                    "max_attempts": 5,
                    "next_retry_at": now.isoformat(),
                    "metadata": {},
                }, on_conflict="idempotency_key").execute()

                logger.info(json.dumps({
                    "job": "check_whatsapp_reminders",
                    "event_type": reminder["event_type"],
                    "appointment_id": apt["id"],
                    "patient_id": patient["id"],
                }))
            except Exception as e:
                logger.error(f"Erro ao processar lembrete {reminder['event_type']} para appointment {apt.get('id')}: {e}")

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration_ms = int((time.time() - start) * 1000)
    logger.info(json.dumps({
        "method": request.method,
        "path": request.url.path,
        "status_code": response.status_code,
        "duration_ms": duration_ms
    }))
    return response

def _cors_allow_origins() -> list[str]:
    defaults = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://[::1]:5173",
        "http://localhost:8000",
        "http://localhost:4173",
        "https://gestio-digital.web.app",
        "https://gestio-digital.firebaseapp.com",
        # Production frontends used in docs/envs
        "https://psicosecretary.web.app",
        "https://psicosecretary.firebaseapp.com",
    ]

    extra_raw = str(os.getenv("CORS_ALLOW_ORIGINS", "")).strip()
    extras = []
    if extra_raw:
        for part in extra_raw.split(","):
            value = part.strip()
            if value:
                extras.append(value)

    merged: list[str] = []
    for origin in [*defaults, *extras]:
        if origin not in merged:
            merged.append(origin)
    return merged


def _cors_dev_regex() -> str | None:
    """In dev mode, match any localhost or private-network origin on any port
    so the app works from other devices on the local network and with any
    Vite-assigned port (5173, 5174, etc.)."""
    if os.getenv("ENV", "development") != "development":
        return None
    return (
        r"https?://(localhost|127\.\d+\.\d+\.\d+|"
        r"10\.\d+\.\d+\.\d+|"
        r"172\.(1[6-9]|2\d|3[01])\.\d+\.\d+|"
        r"192\.168\.\d+\.\d+)(:\d+)?"
    )


# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_allow_origins(),
    allow_origin_regex=_cors_dev_regex(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



app.include_router(patient_router)
app.include_router(appointment_router)
app.include_router(chat_router)
app.include_router(whatsapp_router)
app.include_router(psychologist_router)
app.include_router(finance_router)
app.include_router(finance_records_router)
app.include_router(finance_recurring_router)
app.include_router(finance_accountant_router)
app.include_router(finance_mock_router)
app.include_router(billing_router)
app.include_router(asaas_webhooks_router)
app.include_router(auth_public_router)

# === DORMANT routers (disabled 2026-05-30) ===
# app.include_router(usage_router)
# app.include_router(attendance_router)
# app.include_router(invitations_router)
# app.include_router(ai_router)
# app.include_router(clinical_ai_router)
# app.include_router(feedback_router)
# app.include_router(admin_subscriptions_router)
# app.include_router(admin_accountants_router)
# app.include_router(admin_prompts_router)
# app.include_router(admin_onboarding_router)
# app.include_router(admin_billing_router)
# app.include_router(admin_features_router)
# app.include_router(admin_ai_pricing_router)
# app.include_router(admin_branding_router)
# app.include_router(admin_agentos_router)
# app.include_router(admin_overview_router)
# app.include_router(admin_psychologists_support_router)
# app.include_router(admin_approvals_router)
# app.include_router(admin_ai_tool_calls_router)
app.include_router(admin_router)
# app.include_router(accountants_public_router)


# Configurar jobs periódicos
jobs_registered = False

# Health check a cada 8 horas (somente quando habilitado)
health_service = get_health_check_service()
if health_service and health_service.is_enabled():
    scheduler.add_job(
        health_service.perform_daily_check,
        CronTrigger(hour="4,12,20", minute=0),  # A cada 8 horas: 4:00, 12:00, 20:00
        id="health_check",
        name="Evolution API Health Check",
        replace_existing=True,
    )
    jobs_registered = True
    logger.info("Evolution health-check scheduler enabled.")
else:
    logger.info("Evolution health-check scheduler disabled (missing EVOLUTION_API_URL or EVOLUTION_API_KEY).")

retry_scheduler_enabled = os.getenv("WHATSAPP_OUTBOX_RETRY_SCHEDULER_ENABLED", "1") != "0"
if retry_scheduler_enabled:
    retry_interval_minutes = max(1, int(os.getenv("WHATSAPP_OUTBOX_RETRY_INTERVAL_MINUTES", "1")))
    scheduler.add_job(
        process_whatsapp_retry_queue_job,
        IntervalTrigger(minutes=retry_interval_minutes),
        id="whatsapp_retry_queue",
        name="WhatsApp Retry Queue Processor",
        replace_existing=True,
    )
    jobs_registered = True
    logger.info(
        f"WhatsApp retry scheduler enabled (interval: {retry_interval_minutes} minute(s))."
    )
else:
    logger.info("WhatsApp retry scheduler disabled by config.")

# Reminder job (a cada 15 minutos) — independent of retry scheduler config
reminders_scheduler_enabled = os.getenv("WHATSAPP_REMINDERS_SCHEDULER_ENABLED", "1") != "0"
if reminders_scheduler_enabled:
    scheduler.add_job(
        check_whatsapp_reminders,
        IntervalTrigger(minutes=15),
        id="check_whatsapp_reminders",
        name="Check WhatsApp Reminders",
        replace_existing=True,
    )
    jobs_registered = True
    logger.info("WhatsApp reminders scheduler enabled (interval: 15 minutes).")
else:
    logger.info("WhatsApp reminders scheduler disabled by config.")

# scheduler.start() is now called in the lifespan handler above


@app.get("/")
async def root():
    return {"message": "Welcome to RorschApp API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.get("/admin/system-health")
async def get_system_health():
    """Retorna o status do sistema, incluindo Evolution API."""
    if not health_service or not health_service.is_enabled():
        return {
            "evolution_api": {
                "status": "disabled",
                "error": "Health check desabilitado por configuração ausente."
            }
        }

    supabase = get_supabase_client()
    result = supabase.table("system_health").select("*").eq("health_key", "evolution_api").execute()
    if result.data:
        data = result.data[0]
        return {
            "evolution_api": {
                "status": data.get("status"),
                "last_check": data.get("last_check"),
                "error": data.get("human_error") if data.get("human_error") else data.get("error")
            }
        }
    else:
        return {"evolution_api": {"status": "unknown", "error": "Nenhum check realizado ainda"}}


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    # Use `uvicorn app.main:app --reload` for development with auto-reload.
    uvicorn.run("app.main:app", host="0.0.0.0", port=port)
