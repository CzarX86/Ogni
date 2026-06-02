# External Integrations

**Analysis Date:** 2026-06-01

## APIs & External Services

**AI / LLM Providers:**
- **OpenAI API** - Primary AI provider for agent orchestration
  - SDK: Agno framework abstraction, `openai==2.16.0` (Python)
  - Auth: `OPENAI_API_KEY` env var
  - Configuration: Via Agno framework (`backend/app/agents/`)

**WhatsApp Messaging:**
- **Evolution API** - WhatsApp Business API gateway
  - SDK: REST API calls via httpx (`backend/app/services/whatsapp_service.py`, 11.4KB)
  - Auth: `EVOLUTION_API_KEY` env var, per-instance keys stored in `whatsapp_instances` table
  - Configuration: `EVOLUTION_API_URL` env var
  - Features: Message send, QR code management, instance creation/deletion
  - Webhook: Registered with Evolution API for incoming message events

- **WhatsApp Outbox / Dispatcher** - Reliable message delivery system with retry queue
  - Implementation: `backend/app/services/whatsapp_dispatcher.py` (17.9KB)
  - Retry: Configurable max attempts (`WHATSAPP_OUTBOX_MAX_ATTEMPTS=5` default)
  - Scheduler: APScheduler-based retry processor (1-minute intervals, configurable)
  - Dead-letter: Messages exceeding max attempts go to `dead_letter` status
  - Idempotency: `idempotency_key` prevents duplicate sends
  - Reminders: APScheduler job every 15 min checks appointments for pending reminders

**Payment Processing:**
- **ASAAS** - Payment gateway for subscription billing and financial operations
  - SDK: Custom HTTP client (`backend/app/services/asaas.py`, 8.0KB)
  - Webhooks: `POST /webhooks/asaas` (`backend/app/api/asaas_webhooks.py`)
  - Auth: `ASAAS_API_KEY` env var
  - Dev mode: Mock payment simulation (`backend/app/services/mock_payments.py`, 13KB)

**Web Push Notifications:**
- **VAPID Web Push** - PWA push notification
  - SDK: `pywebpush==2.0.3` (Python)
  - Implementation: `backend/app/services/webpush_service.py`
  - Auth: `WEBPUSH_VAPID_PUBLIC_KEY`, `WEBPUSH_VAPID_PRIVATE_KEY` env vars
  - Table: `notification_subscriptions` stores subscription endpoints

**CAPTCHA:**
- **Cloudflare Turnstile** - OTP request protection (optional)
  - Auth: `AUTH_OTP_CAPTCHA_SECRET` env var
  - Verify URL: `https://challenges.cloudflare.com/turnstile/v0/siteverify`
  - Enabled when `AUTH_OTP_REQUIRE_CAPTCHA=1`
  - Implementation: `backend/app/api/auth_public.py`

## Data Storage

**Databases:**
- **Supabase PostgreSQL** - Primary data store
  - Client (frontend): `@supabase/supabase-js@2.106.0` via `frontend/src/services/supabase.ts`
  - Client (backend): supabase-py via `backend/app/services/supabase.py` (service_role key)
  - Schema: `public` (exposed), `auth` (managed by Supabase)
  - Also exposed: `graphql_public` schema (readonly)
  - 26 SQL migrations in `supabase/migrations/` (00001 through 00026)
  - RLS policies on all tables (bypassed by service_role key)
  - Local dev: `supabase start` on `http://localhost:54321`

**File Storage:**
- **Supabase Storage** - Planned for avatar uploads (avatars stored as Supabase Storage URLs)
  - Current implementation: Avatar URLs resolved via `backend/app/services/avatar_resolver.py`
  - TODO in codebase: Migrate avatar upload to Supabase Storage (not yet connected)

**Caching:**
- No dedicated caching service. All reads go to PostgreSQL.
- APScheduler manages periodic job state in-process.

## Authentication & Identity

**Auth Provider:**
- **Supabase Auth** - Primary user authentication
  - Client SDK: `@supabase/supabase-js` via `frontend/src/services/supabase.ts`
  - Backend verification: Custom JWT verification in `backend/app/services/auth.py` (16.5KB)
  - JWT algorithm: ES256 (Supabase-issued, verified via JWKS endpoint)
  - Fallback algorithm: HS256 with `SUPABASE_JWT_SECRET`
  - Dev bypass: `MOCK_AUTH=1` (returns hardcoded uid/email, **blocked in production**)

- **WhatsApp OTP Auth** - Phone-based authentication for patients/psychologists
  - Endpoints: `POST /auth/whatsapp-code`, `POST /auth/whatsapp-verify`
  - Implementation: `backend/app/api/auth_public.py`
  - OTP delivery: via Evolution API WhatsApp instance
  - Security: OTP hashed with SHA-256 + salt (`AUTH_OTP_SALT`), 10-min TTL, 60s cooldown
  - Max attempts: 5 per OTP, rate-limited at 5/hour per number
  - Token: Custom HS256 JWT generated with `SUPABASE_JWT_SECRET` (24h TTL, no refresh)
  - Storage: `auth_phone_otps` + `auth_phone_identities` tables
  - Security limitation: Tokens cannot be revoked; 24h TTL; shared `SUPABASE_JWT_SECRET` with HS256

## Monitoring & Observability

**Error Tracking:**
- None detected (no Sentry, Datadog, or similar configured)

**Logs:**
- Structured JSON logging via Python `logging` module (`backend/app/main.py`)
- HTTP request middleware logs method, path, status code, duration
- APScheduler logging for background jobs
- Console-based logging only (no log aggregation service)

**Health Monitoring:**
- Health endpoint: `GET /health` (returns `{"status": "healthy"}`)
- Admin health: `GET /admin/system-health` (returns Evolution API status)
- Evolution API health: APScheduler checks every 8 hours, stores in `system_health` table
- Enabled only when `EVOLUTION_API_URL` is configured

## CI/CD & Deployment

**Hosting:**
- **Frontend:** Firebase Hosting (`https://psicosecretary.web.app`)
  - Build: `pnpm build` via Vite
  - Deploy: manual (Firebase CLI)

- **Backend:** Python ASGI host (Uvicorn)
  - Deployment is manual via shell scripts (`deploy-backend.sh`)

- **Supabase:** Supabase Cloud Platform
  - Migrations applied via Supabase CLI

- **WhatsApp API:** Self-hosted Evolution API Docker container

**CI Pipeline:**
- No GitHub Actions detected (`.github/workflows/` does not exist)
- Deployment is manual

## Environment Configuration

**Required env vars (backend):**
- `SUPABASE_URL` - Supabase project URL
- `SUPABASE_SERVICE_ROLE_KEY` - Backend service role key
- `SUPABASE_JWT_SECRET` - JWT secret for verification and token generation
- `EVOLUTION_API_URL` - Evolution API endpoint
- `EVOLUTION_API_KEY` - Evolution API auth
- `OPENAI_API_KEY` - OpenAI API access

**Required env vars (frontend):**
- `VITE_SUPABASE_URL` - Supabase project URL
- `VITE_SUPABASE_ANON_KEY` - Supabase anonymous key
- `VITE_API_URL` - Backend API URL

**Optional env vars (backend):**
- `CORS_ALLOW_ORIGINS` - Additional CORS origins (comma-separated)
- `OWNER_EMAILS_CSV` - Bootstrap owner email list
- `ENV` - Environment name (`production` disables dev bypasses)
- `MOCK_AUTH` - Development mode (blocked in production)
- `ALLOW_INSECURE_AUTH` - Development bypass
- `AUTH_OTP_SALT` - OTP code hashing salt
- `AUTH_OTP_REQUIRE_CAPTCHA` / `AUTH_OTP_CAPTCHA_SECRET` - Turnstile captcha config
- `REQUIRE_VERIFIED_EMAIL` - Email verification enforcement (default: enabled)
- `WHATSAPP_OUTBOX_RETRY_SCHEDULER_ENABLED` - Retry scheduler toggle
- `WHATSAPP_OUTBOX_RETRY_INTERVAL_MINUTES` - Retry interval
- `WHATSAPP_OUTBOX_RETRY_BATCH_SIZE` - Batch size per retry cycle
- `WHATSAPP_REMINDERS_SCHEDULER_ENABLED` - Reminder scheduler toggle

**Secrets location:**
- `backend/.env` - Backend environment variables (not committed, listed in `.gitignore`)
- Frontend env vars set at build time

## Webhooks & Callbacks

**Incoming:**
- **ASAAS Webhook** - Payment event notifications
  - Endpoint: `POST /webhooks/asaas`
  - Implementation: `backend/app/api/asaas_webhooks.py`
  - No auth (public webhook endpoint)

**Outgoing:**
- **Evolution API Webhook Registration** - Backend registers a webhook URL with each Evolution API instance for incoming message events
  - Implementation: `backend/app/services/whatsapp_service.py`

---

*Integration audit: 2026-06-01*
