from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import logging
import json
import time
import os
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.api.usage import router as usage_router
from app.api.patients import router as patient_router
from app.api.appointments import router as appointment_router
from app.api.psychologists import router as psychologist_router
from app.api.finance import router as finance_router
from app.api.chat import router as chat_router
from app.api.whatsapp import router as whatsapp_router
from app.api.invitations import router as invitations_router
from app.api.feedback import router as feedback_router
from app.api.ai import router as ai_router
from app.api.clinical_ai import router as clinical_ai_router
from app.api.admin import router as admin_router
from app.api.auth_public import router as auth_public_router
from app.api.accountants_public import router as accountants_public_router
from app.api.webhooks import router as webhooks_router

from app.services.health_check import get_health_check_service
from app.services.whatsapp_dispatcher import whatsapp_dispatcher

app = FastAPI(title="RorschApp API", version="0.1.0", redirect_slashes=False)

# Scheduler para tarefas automáticas
scheduler = AsyncIOScheduler()

# Structured logging
logger = logging.getLogger("psicosecretary")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)


def _validate_runtime_security_config() -> None:
    if os.getenv("AUTH_OTP_SALT"):
        return
    if os.getenv("AUTH_OTP_SALT_STRICT", "0") == "1":
        raise RuntimeError("AUTH_OTP_SALT_STRICT=1, mas AUTH_OTP_SALT não está configurado.")
    logger.warning("AUTH_OTP_SALT não configurado; usando fallback compatível. Configure para produção.")


_validate_runtime_security_config()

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

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://localhost:4173",
        "https://gestio-digital.web.app",
        "https://gestio-digital.firebaseapp.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



app.include_router(usage_router)
app.include_router(patient_router)
app.include_router(appointment_router)
app.include_router(chat_router)
app.include_router(whatsapp_router)
app.include_router(psychologist_router)
app.include_router(finance_router)
app.include_router(invitations_router)
app.include_router(ai_router)
app.include_router(clinical_ai_router)
app.include_router(feedback_router)
app.include_router(admin_router)
app.include_router(auth_public_router)
app.include_router(accountants_public_router)
app.include_router(webhooks_router)


# Configurar health check recorrente e também na inicialização
health_service = get_health_check_service()
if health_service and health_service.is_enabled():
    # Agendar checks periódicos
    scheduler.add_job(
        health_service.perform_daily_check,
        CronTrigger(hour="4,12,20", minute=0),
        id="health_check_periodic",
        name="Evolution API Periodic Health Check"
    )
    
    # Executar um check imediato (ou agendar para daqui a alguns segundos para não bloquear o boot)
    scheduler.add_job(
        health_service.perform_daily_check,
        trigger='date',
        run_date=datetime.now() + timedelta(seconds=5),
        id="health_check_startup",
        name="Evolution API Startup Health Check"
    )
    
    scheduler.start()
    logger.info("Evolution health-check scheduler enabled with startup check.")

    # Retry queue for WhatsApp outbox (best effort).
    scheduler.add_job(
        whatsapp_dispatcher.process_retry_queue,
        trigger='interval',
        seconds=30,
        id="whatsapp_outbox_retry",
        name="WhatsApp Outbox Retry Worker",
        replace_existing=True,
    )
else:
    logger.info("Evolution health-check scheduler disabled (missing EVOLUTION_API_URL or EVOLUTION_API_KEY).")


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

    db = health_service.db
    doc = db.collection("system_health").document("evolution_api").get()
    if doc.exists:
        data = doc.to_dict()
        last_check = data.get("last_check")
        
        # Garantir que last_check seja enviado de forma que o frontend possa lidar
        # Se for um datetime do Python (vindo do Firestore SDK), o FastAPI/pydantic 
        # converterá para ISO string.
        
        return {
            "evolution_api": {
                "status": data.get("status"),
                "last_check": last_check,
                "error": data.get("human_error") or data.get("error")
            }
        }
    else:
        return {"evolution_api": {"status": "unknown", "error": "Nenhum check realizado ainda"}}


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    # Note: reload=True only works if passed as a string "app.main:app"
    # For now, we'll suggest the user use uvicorn --reload if they want automatic restarts
    # or we can change how we run it.
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, reload=True)
