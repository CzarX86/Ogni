"""Declarative registry of expected environment variables.

Does NOT expose values — only metadata and whether each var is set.
Used by GET /admin/env-registry for ops visibility.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class EnvVar:
    key: str
    category: str
    description: str
    required: bool = False
    default: Optional[str] = None


CATEGORIES = {
    "supabase": "Supabase Platform",
    "ai": "AI / LLM Models",
    "whatsapp": "WhatsApp / Evolution API",
    "auth": "Authentication & OTP",
    "webhook": "Webhooks",
    "push": "Push Notifications",
    "supervision": "Supervision Reminders",
    "infra": "Infrastructure & URLs",
}


ENV_REGISTRY: list[EnvVar] = [
    # ── Supabase ──
    EnvVar(key="SUPABASE_URL", category="supabase", required=True,
           description="URL do projeto Supabase (ex: https://xxx.supabase.co)"),
    EnvVar(key="SUPABASE_ANON_KEY", category="supabase", required=True,
           description="Chave anon/publica do Supabase"),
    EnvVar(key="SUPABASE_SERVICE_ROLE_KEY", category="supabase", required=True,
           description="Chave service_role (admin) do Supabase"),
    EnvVar(key="SUPABASE_JWT_SECRET", category="supabase", required=True,
           description="Shared secret para verificacao de JWT HS256 do Supabase"),

    # ── AI ──
    EnvVar(key="OPENAI_API_KEY", category="ai", required=True,
           description="Chave de API OpenAI para modelos de chat"),
    EnvVar(key="AI_EXECUTION_DEADLINE_SECONDS", category="ai", required=False, default="30",
           description="Timeout padrao para respostas da AI (segundos)"),
    EnvVar(key="AI_SIMPLE_MESSAGE_DEADLINE_SECONDS", category="ai", required=False, default="10",
           description="Timeout para mensagens simples (< 5 palavras)"),
    EnvVar(key="AI_EXECUTION_MAX_ATTEMPTS", category="ai", required=False, default="1",
           description="Numero maximo de tentativas (1 = falha rapida)"),
    EnvVar(key="AI_EXECUTION_RETRY_BACKOFF_SECONDS", category="ai", required=False, default="2",
           description="Backoff entre retentativas da AI (segundos)"),
    EnvVar(key="AI_FAST_MODEL_ID", category="ai", required=False,
           description="Modelo AI rapido para tarefas simples"),
    EnvVar(key="AI_COMPLEX_MODEL_ID", category="ai", required=False,
           description="Modelo AI complexo para tarefas analiticas"),
    EnvVar(key="AI_DEFAULT_MODEL_ID", category="ai", required=False,
           description="Modelo AI padrao (fallback)"),

    # ── WhatsApp / Evolution API ──
    EnvVar(key="EVOLUTION_API_URL", category="whatsapp", required=True,
           description="URL base da Evolution API (WhatsApp)"),
    EnvVar(key="EVOLUTION_API_KEY", category="whatsapp", required=True,
           description="API key global da Evolution API"),
    EnvVar(key="EVOLUTION_API_KEY_STRICT", category="whatsapp", required=False,
           description="API key alternativa com validacao estrita"),
    EnvVar(key="EVOLUTION_INSTANCE_INTEGRATION", category="whatsapp", required=False,
           description="Nome da instancia de integracao Evolution API"),
    EnvVar(key="EVOLUTION_API_TIMEOUT", category="whatsapp", required=False, default="30",
           description="Timeout para chamadas a Evolution API (segundos)"),
    EnvVar(key="EVOLUTION_API_RETRIES", category="whatsapp", required=False, default="3",
           description="Numero de retentativas em falhas de rede"),
    EnvVar(key="EVOLUTION_API_RETRY_BACKOFF", category="whatsapp", required=False, default="1.0",
           description="Multiplicador de backoff entre retentativas"),
    EnvVar(key="EVOLUTION_REQUIRE_HTTPS", category="whatsapp", required=False, default="1",
           description="Exigir HTTPS nas chamadas a Evolution API"),
    EnvVar(key="EVOLUTION_ALLOW_INSECURE_HTTP", category="whatsapp", required=False, default="0",
           description="Permitir HTTP inseguro (apenas dev local)"),
    EnvVar(key="EVOLUTION_WEBHOOK_SECRET", category="whatsapp", required=False,
           description="Secret para verificacao de assinatura de webhooks"),
    EnvVar(key="AUTH_WHATSAPP_INSTANCE_NAME", category="whatsapp", required=True,
           description="Nome da instancia Evolution usada para auth publica (OTP)"),
    EnvVar(key="WHATSAPP_INVITE_MAX_PER_HOUR", category="whatsapp", required=False, default="20",
           description="Limite de convites WhatsApp por hora"),
    EnvVar(key="WHATSAPP_INVITE_MAX_PER_IP_PER_HOUR", category="whatsapp", required=False, default="10",
           description="Limite de convites por IP por hora"),
    EnvVar(key="WHATSAPP_OUTBOX_MAX_ATTEMPTS", category="whatsapp", required=False, default="5",
           description="Maximo de tentativas de envio no outbox"),
    EnvVar(key="WHATSAPP_OUTBOX_BASE_RETRY_SECONDS", category="whatsapp", required=False, default="60",
           description="Intervalo base entre retentativas do outbox"),
    EnvVar(key="WHATSAPP_OUTBOX_RETRY_DEADLINE_SECONDS", category="whatsapp", required=False, default="86400",
           description="Prazo maximo para retentativas (24h)"),
    EnvVar(key="WHATSAPP_OUTBOX_RETRY_SCHEDULER_ENABLED", category="whatsapp", required=False, default="1",
           description="Habilitar scheduler de retry do outbox"),
    EnvVar(key="WHATSAPP_OUTBOX_RETRY_INTERVAL_MINUTES", category="whatsapp", required=False, default="1",
           description="Intervalo do scheduler de retry (minutos)"),
    EnvVar(key="WHATSAPP_OUTBOX_RETRY_BATCH_SIZE", category="whatsapp", required=False, default="10",
           description="Tamanho do lote de retry do outbox"),
    EnvVar(key="WHATSAPP_SEND_MAX_PER_INSTANCE_PER_MIN", category="whatsapp", required=False, default="30",
           description="Limite de envios por instancia por minuto"),
    EnvVar(key="WHATSAPP_SEND_MAX_PER_NUMBER_PER_MIN", category="whatsapp", required=False, default="5",
           description="Limite de envios por numero por minuto"),

    # ── Auth / OTP ──
    EnvVar(key="AUTH_OTP_SALT", category="auth", required=False,
           description="Salt para hash de codigos OTP"),
    EnvVar(key="AUTH_OTP_SALT_STRICT", category="auth", required=False,
           description="Salt estrito para OTP (validacao adicional)"),
    EnvVar(key="AUTH_OTP_TTL_MINUTES", category="auth", required=False, default="5",
           description="Tempo de vida do codigo OTP (minutos)"),
    EnvVar(key="AUTH_OTP_COOLDOWN_SECONDS", category="auth", required=False, default="30",
           description="Tempo minimo entre reenvios de OTP"),
    EnvVar(key="AUTH_OTP_MAX_REQUESTS_PER_HOUR", category="auth", required=False, default="10",
           description="Maximo de solicitacoes OTP por hora"),
    EnvVar(key="AUTH_OTP_MAX_ATTEMPTS", category="auth", required=False, default="5",
           description="Maximo de tentativas de verificacao OTP"),
    EnvVar(key="AUTH_OTP_MAX_REQUESTS_PER_IP_PER_HOUR", category="auth", required=False, default="20",
           description="Maximo de OTP por IP por hora"),
    EnvVar(key="AUTH_OTP_MAX_REQUESTS_PER_DEVICE_PER_HOUR", category="auth", required=False, default="10",
           description="Maximo de OTP por device por hora"),
    EnvVar(key="AUTH_OTP_REQUIRE_CAPTCHA", category="auth", required=False, default="0",
           description="Exigir CAPTCHA para solicitacao de OTP"),
    EnvVar(key="AUTH_OTP_CAPTCHA_SECRET", category="auth", required=False,
           description="Secret key do servico de CAPTCHA"),
    EnvVar(key="AUTH_OTP_CAPTCHA_VERIFY_URL", category="auth", required=False,
           description="URL de verificacao do servico de CAPTCHA"),

    # ── Webhooks ──
    EnvVar(key="OPS_ALERT_WEBHOOK_URL", category="webhook", required=False,
           description="URL de webhook para alertas operacionais (ex: Discord/Slack)"),

    # ── Push ──
    EnvVar(key="WEBPUSH_VAPID_PUBLIC_KEY", category="push", required=False,
           description="Chave publica VAPID para Web Push"),
    EnvVar(key="WEBPUSH_VAPID_PRIVATE_KEY", category="push", required=False,
           description="Chave privada VAPID para Web Push"),
    EnvVar(key="WEBPUSH_VAPID_SUBJECT", category="push", required=False,
           description="Subject VAPID (mailto: ou URL do app)"),

    # ── Infrastructure ──
    EnvVar(key="PUBLIC_APP_URL", category="infra", required=False,
           description="URL publica do frontend usada em links dinamicos (convites, calendario)"),

    # ── Supervision ──
    EnvVar(key="SUPERVISION_REMINDER_WORKER_ENABLED", category="supervision", required=False, default="0",
           description="Habilitar worker de lembretes de supervisao"),
    EnvVar(key="SUPERVISION_REMINDER_INTERVAL_MINUTES", category="supervision", required=False, default="60",
           description="Intervalo do worker de lembretes (minutos)"),
]


def get_env_status() -> dict:
    """Return status of all registered env vars without exposing values."""
    variables: list[dict] = []
    for var in ENV_REGISTRY:
        value = os.getenv(var.key)
        variables.append({
            "key": var.key,
            "category": var.category,
            "description": var.description,
            "required": var.required,
            "is_set": value is not None and value.strip() != "",
            "has_default": var.default is not None,
        })

    total = len(variables)
    set_count = sum(1 for v in variables if v["is_set"])
    missing_required = sum(
        1 for v in variables if v["required"] and not v["is_set"]
    )

    return {
        "variables": variables,
        "categories": CATEGORIES,
        "summary": {
            "total": total,
            "set": set_count,
            "missing": total - set_count,
            "missing_required": missing_required,
        },
    }
