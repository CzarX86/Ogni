# External Integrations

**Analysis Date:** 2026-05-19

## APIs & External Services

**AI / LLM Providers:**
- **OpenAI API** - Primary AI provider for agent orchestration and specialized agents
  - SDK: `openai==2.16.0` (Python), `agno` framework abstraction via `backend/app/services/ai_model_factory.py`
  - Models: `gpt-3.5-turbo` (fast/simple tasks), `gpt-4o-mini` (orchestrator default)
  - Auth: `OPENAI_API_KEY` env var in `backend/.env`
  - Configuration: `AI_FAST_MODEL_ID`, `AI_COMPLEX_MODEL_ID`, `AI_DEFAULT_MODEL_ID` env vars

- **DeepSeek API** - Secondary AI provider for complex/analytical tasks
  - SDK: OpenAI-compatible client (shared `openai` SDK with base URL override)
  - Models: `deepseek-chat` (default and complex tasks per `backend/.env.example`)
  - Auth: `DEEPSEEK_API_KEY` env var (confirmed via git history: `ac6eb54c fix: Add dotenv loading to enable DEEPSEEK_API_KEY`)
  - Configured via `AI_DEFAULT_MODEL_ID=deepseek-chat` and `AI_COMPLEX_MODEL_ID=deepseek-chat`

**WhatsApp Messaging:**
- **Evolution API v2.3.7** - WhatsApp Business API gateway
  - Source: Docker image `evoapicloud/evolution-api:v2.3.7` (`docker/evolution/docker-compose.yml`)
  - SDK: REST API calls via HTTPX (`backend/app/services/whatsapp_service.py`, `backend/app/agents/tools/whatsapp.py`)
  - Auth: `EVOLUTION_API_KEY` env var
  - Instance type: `WHATSAPP-BAILEYS` (Baileys-based instance)
  - Configuration: `EVOLUTION_API_URL=http://localhost:8080`, retry/timeout settings
  - Webhook secret: `EVOLUTION_WEBHOOK_SECRET` (optional verification)
  - Dependencies: PostgreSQL 15 (`evolution_db`), Redis Alpine (`evolution_redis`)
  - Port: `8080:8080`

- **WhatsApp Outbox / Dispatcher** - Reliable message delivery system
  - Implementation: `backend/app/services/whatsapp_dispatcher.py`
  - Retry queue: `WHATSAPP_OUTBOX_MAX_ATTEMPTS=5`, `WHATSAPP_OUTBOX_BASE_RETRY_SECONDS=30`
  - Scheduler: APScheduler-based retry processor (`WHATSAPP_OUTBOX_RETRY_SCHEDULER_ENABLED=1`)
  - Rate limits: 180/min per instance, 20/min per number

**Web Push Notifications:**
- **VAPID Web Push** - PWA push notification fallback
  - SDK: `pywebpush==2.1.0` (Python)
  - Implementation: `backend/app/services/webpush_service.py`
  - Auth: `WEBPUSH_VAPID_PUBLIC_KEY`, `WEBPUSH_VAPID_PRIVATE_KEY` env vars
  - Subject: `mailto:ops@psicosecretary.com`

**CAPTCHA:**
- **Cloudflare Turnstile** - OTP request protection
  - Auth: `AUTH_OTP_CAPTCHA_SECRET` env var
  - Verify URL: `https://challenges.cloudflare.com/turnstile/v0/siteverify`
  - Client-side widget required when `AUTH_OTP_REQUIRE_CAPTCHA=1`

## Data Storage

**Databases:**
- **Firebase Firestore** - Primary data store (both frontend and backend)
  - Client (frontend): `firebase@12.8.0` SDK via `frontend/src/services/firebase.ts`
  - Admin (backend): `firebase_admin==7.1.0` via `backend/app/services/firebase.py`
  - Admin credential: `backend/gestio-digital-firebase-adminsdk-fbsvc-ec83f9f87b.json`
  - Emulator: `firebase emulators:start --import=./.firebase-data --export-on-exit=./.firebase-data` (port 8080)
  - Rules: `firestore.rules` at project root
  - Project: `gestio-digital`
  - Persistent cache: Opt-in via `VITE_FIREBASE_ENABLE_PERSISTENT_CACHE=true` with multi-tab manager

- **PostgreSQL 15** - Evolution API database
  - Deployment: Docker container (`postgres:15-alpine`)
  - Port: `5442:5432` (local)
  - Credentials: `evolution` / `evolution_pass`
  - Database: `evolution_db`
  - Purpose: Stores WhatsApp instance data, messages, contacts for Evolution API

- **Redis** - Evolution API cache/message queuing
  - Deployment: Docker container (`redis:alpine`)
  - Purpose: In-memory cache for Evolution API

**File Storage:**
- **Google Cloud Storage** - File uploads and static assets
  - SDK: `google-cloud-storage==3.8.0` (Python)
  - Auth: Via Firebase Admin SDK / Google Cloud credentials
  - Bucket: Inferred from Firestore project (`gestio-digital.firebasestorage.app` per frontend env)

**Caching:**
- Firebase Firestore persistent local cache (optional)
- No dedicated caching service beyond Firestore and Redis (Evolution API)

## Authentication & Identity

**Auth Provider:**
- **Firebase Authentication** - Primary user authentication
  - Client SDK: `firebase/auth` via `frontend/src/services/firebase.ts`
  - Admin SDK: `firebase-admin` via `backend/app/services/auth.py`
  - Methods: Email/password, Google Sign-In (OAuth), Custom tokens
  - Backend verification: Firebase ID tokens validated via Firebase Admin SDK
  - Mock auth: `MOCK_AUTH=1` env var for local development (no real Firebase dependency)
  - Dev login: `VITE_ALLOW_DEV_LOGIN` frontend env var controls dev auth UI
  - Emulators: Auto-connect when project ID starts with `demo-`
  - Project: `gestio-digital`

- **OTP Authentication** - WhatsApp-based OTP for public auth
  - Implementation: `backend/app/api/auth_public.py`
  - Delivery: via Evolution API WhatsApp instance (`AUTH_WHATSAPP_INSTANCE_NAME`)
  - Security: OTP hashing with salt (`AUTH_OTP_SALT`), configurable TTL (10min), cooldown (60s), rate limits
  - Max attempts: 5, Max requests: 5/hour per number, 20/hour per IP/device

## Monitoring & Observability

**Error Tracking:**
- None detected (no Sentry, Datadog, or similar configured)

**Logs:**
- Structured JSON logging via Python `logging` module (`backend/app/main.py`)
- HTTP request middleware logs method, path, status code, duration
- Background scheduler logs for WhatsApp retry queue
- Console-based logging only (no log aggregation service detected)

**Health Monitoring:**
- Custom health check scripts: `health_check_production.sh`, `health-check-monitor.sh`
- Backend health endpoint: `GET /health` (returns `{"status": "healthy"}`)
- Evolution API health check: Scheduled via APScheduler every 8 hours, stores results in Firestore `system_health` collection
- System health endpoint: `GET /admin/system-health`

## CI/CD & Deployment

**Hosting:**
- **Frontend:** Firebase Hosting (`https://gestio-digital.web.app`, `https://psicosecretary.web.app`)
  - SPA rewrite: `firebase.json` rewrites all routes to `/index.html`
  - Deploy command: `firebase deploy --only hosting`

- **Backend:** Google Cloud Run
  - Region: `us-central1`
  - Container: `gcr.io/gestio-digital/psicosecretary-backend:latest`
  - Resource: 1GB memory, 1 CPU, max 10 instances, 300s timeout, 80 concurrency
  - Port: 8080
  - Auth: `--allow-unauthenticated` (public API with token-based auth)
  - Deploy commands in `root/package.json` scripts

- **WhatsApp API:** Self-hosted Docker (Evolution API container)
  - Deployed via `auto_deploy.sh` and `docker-compose` on external server

**CI Pipeline:**
- No GitHub Actions detected (`.github/workflows/` directory does not exist)
- Deployment is manual via shell scripts (`deploy-production.sh`, `deploy-backend.sh`, `quick_deploy.sh`)

## Environment Configuration

**Required env vars (backend):**
- `OPENAI_API_KEY` - OpenAI API access
- `FIREBASE_SERVICE_ACCOUNT_PATH` - Firebase admin credential path
- `EVOLUTION_API_URL` - Evolution API endpoint
- `EVOLUTION_API_KEY` - Evolution API authentication

**Required env vars (frontend):**
- `VITE_FIREBASE_API_KEY`
- `VITE_FIREBASE_AUTH_DOMAIN`
- `VITE_FIREBASE_PROJECT_ID`
- `VITE_FIREBASE_STORAGE_BUCKET`
- `VITE_FIREBASE_MESSAGING_SENDER_ID`
- `VITE_FIREBASE_APP_ID`
- `VITE_API_URL` - Backend API URL

**Optional env vars (backend):**
- `AI_FAST_MODEL_ID`, `AI_COMPLEX_MODEL_ID`, `AI_DEFAULT_MODEL_ID` - Model selection
- `DEEPSEEK_API_KEY` - DeepSeek API access
- `WEBPUSH_VAPID_PUBLIC_KEY`, `WEBPUSH_VAPID_PRIVATE_KEY` - Web Push
- `AUTH_OTP_SALT`, `AUTH_OTP_CAPTCHA_SECRET` - OTP security
- `EVOLUTION_WEBHOOK_SECRET` - WhatsApp webhook verification
- `OPS_ALERT_WEBHOOK_URL` - Ops alerting
- `CORS_ALLOW_ORIGINS` - Additional CORS origins
- `MOCK_AUTH` - Development mode
- `PUBLIC_APP_URL` - Public frontend URL for dynamic links

**Secrets location:**
- Backend `.env` file (not committed, listed in `.gitignore`)
- Backend Firebase admin credential JSON (`backend/gestio-digital-firebase-adminsdk-*.json` - committed, should be secret-managed)
- Frontend `.env` files (`frontend/.env`, `frontend/.env.production`)
- Evolution API `.env.evolution` in `docker/evolution/`

## Webhooks & Callbacks

**Incoming:**
- **Evolution API Webhook** - WhatsApp message events
  - Endpoint: Backend endpoint registered with Evolution API instance
  - Secret verification: `EVOLUTION_WEBHOOK_SECRET` (optional)
  - Implementation: `backend/app/services/whatsapp_service.py` / `backend/app/api/whatsapp.py`

**Outgoing:**
- **Ops Alert Webhook** - Operational alerts
  - URL: `OPS_ALERT_WEBHOOK_URL` env var (optional)
  - Trigger: System health failures, critical errors (inferred from health check service)

## Supabase Migration (Planned)

A migration from Firebase to Supabase is documented in `.planning/notes/supabase-migration-strategy.md`. The planned approach is:
- **Strategy:** Strangler Fig pattern (progressive migration)
- **Platform:** Supabase (PostgreSQL + Auth + Storage)
- **User migration:** Custom migration path from Firebase Auth
- **Status:** Planning phase only -- no Supabase code deployed yet. Pending tasks in `.planning/todos/pending/setup-supabase-auth.md` and `.planning/todos/pending/firestore-postgresql-inventory.md`

---

*Integration audit: 2026-05-19*
