<!-- refreshed: 2026-06-02 -->
# Architecture

**Analysis Date:** 2026-06-02

## System Overview

```text
┌─────────────────────────────────────────────────────────────────────┐
│                     CLIENT LAYER (Vue 3 SPA + PWA)                  │
│  `frontend/src/`                                                      │
│  Views  |  Components  |  Composables  |  API Client  |  Router     │
└────────────────────────────────┬────────────────────────────────────┘
                                 │ HTTPS (JSON) + Bearer JWT
                                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      API LAYER (FastAPI Backend)                     │
│                        `backend/app/api/`                             │
│  patients.py | chat/  | auth_public.py | admin/ | whatsapp.py      │
│  psychologists.py | appointments.py | finance/ | billing.py         │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     SERVICE LAYER (Business Logic)                   │
│                       `backend/app/services/`                          │
│  auth.py | supabase.py | whatsapp_service.py | asaas.py |           │
│  whatsapp_dispatcher.py | feature_access.py | approval_manager.py   │
└───────────────────────────┬─────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        AI AGENT LAYER (Agno)                         │
│                       `backend/app/agents/`                            │
│  secretary.py | orchestrator.py | specialized/*.py | tools/*.py     │
└───────────────────────────┬─────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────────┐
│                  DATA / EXTERNAL LAYER                                 │
│  Supabase PostgreSQL | Supabase Auth | Evolution API | ASAAS | OpenAI│
│  `supabase/`          | (JWT-based)   | (WhatsApp)  | (Payments)    │
└─────────────────────────────────────────────────────────────────────┘
```

## Component Responsibilities

| Component | Responsibility | File |
|-----------|----------------|------|
| FastAPI App | HTTP server, middleware, CORS, router mounting, background scheduler | `backend/app/main.py` |
| API Routers | Request handlers per domain (CRUD + business actions) | `backend/app/api/*.py` |
| Services | Business logic, external integrations, auth, AI execution | `backend/app/services/*.py` |
| Pydantic Models | Domain models with validation, serialization, type safety | `backend/app/models/*.py` |
| Supabase Client | DB singleton using service_role key (bypasses RLS) | `backend/app/services/supabase.py` |
| Auth Service | JWT verification (ES256 via JWKS, HS256 fallback), role resolution | `backend/app/services/auth.py` |
| Agent Orchestrator | Multi-agent coordination via Agno | `backend/app/agents/orchestrator.py` |
| Secretary Agent | Main orchestrator for virtual secretary (21KB) | `backend/app/agents/secretary.py` |
| Specialized Agents | Domain-specific AI agents (scheduling, clinical, finance, patient_care) | `backend/app/agents/specialized/*.py` |
| Agent Tools | Actionable tool implementations (patients, scheduler, WhatsApp, etc.) | `backend/app/agents/tools/*.py` |
| Vue 3 App | Client-side SPA with PWA support | `frontend/src/` |
| Vue Router | Client-side routing, navigation guards, perspective guard | `frontend/src/router/index.ts` |
| API Client | HTTP client to backend with auto Bearer token injection | `frontend/src/services/api.ts` |
| Supabase JS Client | Frontend Supabase client for Auth session management | `frontend/src/services/supabase.ts` |
| Composables | Shared reactive state and logic (auth, perspective, appointments, etc.) | `frontend/src/composables/*.ts` |
| Perspective Config | Route-per-perspective whitelist (owner, psychologist, patient, accountant) | `frontend/src/config/perspectiveAccess.ts` |

## Pattern Overview

**Overall:** Modular monolith backend with domain-based routing, serving a Vue 3 SPA frontend. The backend follows a Router -> Service -> Model -> Data layer separation. AI functionality is encapsulated in an agent subsystem using the Agno framework for multi-agent orchestration.

**Key Characteristics:**
- Domain-organized API routes using FastAPI `APIRouter` with domain prefixes
- Supabase PostgreSQL as primary data store with Pydantic model mapping (no ORM)
- Supabase Auth for email login + Custom HS256 JWT for WhatsApp OTP login
- RBAC (owner, psychologist, patient, accountant) via JWT claims + bootstrap email list
- AI agents use a multi-agent pattern with a central orchestrator and specialized sub-agents
- Background scheduler (APScheduler) for periodic tasks (WhatsApp retry queue, reminders, health checks)
- Frontend is a single-page application with Vue 3 Composition API and TypeScript
- No Pinia/Vuex — state managed through composable module-level refs
- Auth is dual-path: Supabase Auth ES256 JWT + Custom HS256 JWT (WhatsApp OTP)
- Backend uses `SUPABASE_SERVICE_ROLE_KEY` which bypasses RLS — requires explicit tenant filtering

## Layers

**API Layer:**
- Purpose: HTTP request handling, parameter validation, response formatting
- Location: `backend/app/api/`
- Contains: FastAPI router modules (one per domain), admin sub-routers, finance sub-routers, chat sub-routers
- Depends on: `app/services/` for business logic, `app/models/` for schemas, FastAPI Depends for auth
- Used by: Frontend SPA, external webhook callers (ASAAS webhooks)

**Service Layer:**
- Purpose: Business logic, external integrations, AI execution, data access
- Location: `backend/app/services/`
- Contains: Service functions (auth.py, supabase.py, whatsapp_service.py, asaas.py, etc.)
- Depends on: `app/models/` for typed data, external SDKs (supabase-py, openai, httpx)
- Used by: API layer route handlers

**Model Layer:**
- Purpose: Type-safe data contracts with validation and serialization
- Location: `backend/app/models/`
- Contains: Domain-organized Pydantic models (base, patient, psychologist, appointments, clinical, finance, ai, supervision) + legacy monolith `schemas.py` (deprecated)
- Depends on: Pydantic
- Used by: API layer and Service layer

**Agent Layer:**
- Purpose: AI-powered multi-agent orchestration for the virtual secretary
- Location: `backend/app/agents/`
- Contains: Secretary agent, orchestrator, specialized agents (scheduling, clinical, finance, patient_care), tools, prompts, model definitions
- Depends on: `app/services/` (ai_model_factory, ai_execution), Agno SDK, OpenAI
- Used by: Chat API route handler

**Frontend Application Layer:**
- Purpose: Client-side user interface
- Location: `frontend/src/`
- Contains: Views, components, composables, services, router, config
- Depends on: Vue 3, Vue Router, @supabase/supabase-js, Tailwind CSS, Reka UI
- Used by: End users (therapists — owner/psychologist perspectives)

## Data Flow

### Primary Request Path

1. **Entry and authentication** — Frontend `api.ts` makes HTTP request to backend, attaching Supabase JWT via Authorization header. Public endpoints (auth, health) skip auth. (`frontend/src/services/api.ts`, `backend/app/services/auth.py`)
2. **Route handling** — FastAPI route function receives request, extracts parameters, calls `get_current_user` dependency for auth verification. (`backend/app/api/patients.py`)
3. **Business logic** — Route handler calls service functions. Services interact with Supabase PostgreSQL (via supabase-py client), AI models, or external APIs. (`backend/app/services/supabase.py`)
4. **Data access** — supabase-py client reads/writes to PostgreSQL. All queries must include explicit `psychologist_id` filter (service_role bypasses RLS). (`backend/app/services/supabase.py`)
5. **Response** — Route returns Pydantic model or dict, FastAPI serializes to JSON response.

### AI Agent Request Path

1. **Chat request** — Frontend sends message to chat API endpoint. (`backend/app/api/chat/`)
2. **Orchestrator activation** — Secretary agent is instantiated, creates Agno Team with specialized agents. (`backend/app/agents/secretary.py`)
3. **Agent delegation** — Orchestrator delegates to specialized agents (SchedulingAgent, PatientCareAgent, FinanceAgent, ClinicalAgent). (`backend/app/agents/specialized/*.py`)
4. **Tool execution** — Agents use tools defined in `app/agents/tools/*.py` for actions (create patient, schedule appointment, send WhatsApp message). (`backend/app/agents/tools/`)
5. **Human approval loop** — Sensitive actions go through `approval_manager.py` which creates HL (human loop) approval tasks. (`backend/app/services/approval_manager.py`)
6. **Response** — Orchestrator returns structured result back to chat route.

### Background Job Flow

1. **Scheduler startup** — APScheduler jobs registered in `main.py` based on env config. (`backend/app/main.py`)
2. **WhatsApp retry** — `whatsapp_dispatcher.process_retry_queue()` runs every N minutes to retry failed WhatsApp message sends from outbox. (`backend/app/services/whatsapp_dispatcher.py`)
3. **WhatsApp reminders** — `check_whatsapp_reminders()` runs every 15 minutes, checks appointments for pending reminder notifications. (`backend/app/main.py`)
4. **Health checks** — `health_service.perform_daily_check()` runs at 4/12/20 hour marks to verify Evolution API health. (`backend/app/services/health_check.py`)

**State Management:**
- Backend: Stateless HTTP requests; state lives in PostgreSQL (via supabase-py)
- Frontend: Vue 3 `ref()`/`computed()` for local state, composables for shared state across components
- Auth state: `supabase.auth.onAuthStateChange` triggers auth user reactive ref in `useAuth` composable
- Perspective (role): Session storage + `usePerspective` composable
- UI preferences: Local storage via `useUIPreferences` — density, sidebar, preferred perspective

## Key Abstractions

**Supabase Client (Backend):**
- Purpose: Singleton supabase-py client using service_role key for database access
- Examples: `backend/app/services/supabase.py`
- Pattern: Lazy singleton, direct table queries with explicit psychologist_id filters

**Auth Service:**
- Purpose: JWT verification (ES256 via JWKS or HS256 fallback), role resolution (owner/psychologist/patient/accountant), mock auth for dev
- Examples: `backend/app/services/auth.py` (16.5KB)
- Pattern: FastAPI `Depends` callable returning decoded token or psychologist ID

**Secretary Agent:**
- Purpose: Main AI agent using Agno for multi-agent conversations
- Examples: `backend/app/agents/secretary.py` (21KB)
- Pattern: Agno Agent with tool functions for patient management, scheduling, finance, WhatsApp

**Agent Toolkit:**
- Purpose: Actionable tools that agents can invoke (9 tool modules)
- Examples: `backend/app/agents/tools/scheduler.py` (10KB), `patients.py` (6.5KB)
- Pattern: Python functions decorated/registered as agent tools

**BaseIDModel:**
- Purpose: Base Pydantic model with auto-generated UUID `id` and datetime timestamps
- Examples: `backend/app/models/base.py`
- Pattern: `pydantic.BaseModel` with `Field(default_factory=...)` for defaults

**Perspective System:**
- Purpose: Role-based UI perspective management (owner/psychologist/patient/accountant)
- Examples: `frontend/src/composables/usePerspective.ts`
- Pattern: Shared composable with session-synced perspective ref + route whitelist

## Entry Points

**Backend Entry Point:**
- Location: `backend/app/main.py`
- Triggers: `uvicorn app.main:app --reload` (dev) or deployed ASGI server
- Responsibilities: Create FastAPI app, configure CORS, mount routers, start APScheduler, define root/health endpoints

**Frontend Entry Point:**
- Location: `frontend/index.html` (loads `src/main.ts`)
- Triggers: Browser load
- Responsibilities: Mount Vue app, initialize router, setup PWA auto-update

**Service Worker:**
- Location: `frontend/src/sw.ts`
- Triggers: PWA service worker lifecycle (via vite-plugin-pwa injectManifest)
- Responsibilities: Cache management, offline support, PWA install

## Architectural Constraints

- **Threading:** FastAPI runs on ASGI (uvicorn) with async event loop. Background tasks use APScheduler's `AsyncIOScheduler`. All I/O operations are async (HTTP calls, AI model calls).
- **Global state:** Module-level singleton `_supabase` in `backend/app/services/supabase.py`. Shared module-level `authUser` ref exported from `frontend/src/composables/useAuth.ts`.
- **Multi-tenancy:** Data isolation via explicit `psychologist_id` filter on every database query. Backend uses service_role key which bypasses RLS, so tenant isolation is purely application-enforced. A configurable `cancellation_window_hours` setting is introduced in `PsychologistSettings` for granular, tenant-level free cancellation periods (e.g. 24h).
- **Dynamic Billing Engine:** Monthly package (pacote mensal) faturamento is calculated dynamically via calendar math and appointment cancellation attribution (`cancelled_by`, `cancelled_at`, `is_justified` columns on `appointments` table), allowing manual bypass abonos by the therapist in real-time.
- **Dual auth paths:** Supabase Auth (ES256) for email/password + Custom HS256 JWT for WhatsApp OTP. WhatsApp tokens have 24h TTL and NO revocation mechanism.
- **Production security:** `MOCK_AUTH` and emulator bypasses explicitly blocked in prod via `_is_production_environment()` check in `backend/app/services/auth.py`.

## Anti-Patterns

### Large Monolithic Route Files

**What happens:** `backend/app/api/finance.py` is 2,065 lines. `supervision.py` is 1,214 lines (dormant). `backend/app/models/schemas.py` is 34.7KB (legacy catch-all).
**Why it's wrong:** Large files violate single responsibility, are hard to test, and create merge conflicts.
**Do this instead:** Continue the modularization pattern already started — `finance/` package, `admin/` package, `chat/` package. Split remaining monolithic files.

### Dynamic Import Fragility in Admin Package

**What happens:** `backend/app/api/admin/__init__.py` uses `importlib.util.spec_from_file_location()` to dynamically import the legacy `admin.py` for WhatsApp auth-instance routes.
**Why it's wrong:** Documented as `FIXME(FRAGILE)` — relative imports in the legacy file can break silently.
**Do this instead:** Move the remaining WhatsApp routes from `admin.py` into the `admin/` package and remove the dynamic import entirely.

### Dormant Commented-Out Code

**What happens:** 17 backend routers, 29 frontend routes, entire component/page trees are commented out rather than deleted. The commented-out code is scattered across `main.py`, `router/index.ts`, and `perspectiveAccess.ts`.
**Why it's wrong:** Stale code diverges from active codebase. Reactivation becomes harder as the APIs change.
**Do this instead:** Delete the dormant modules. They exist in git history.

### No Refresh Token for WhatsApp Auth

**What happens:** WhatsApp OTP auth generates HS256 JWTs directly with `SUPABASE_JWT_SECRET`. No refresh token mechanism. 24h fixed TTL.
**Why it's wrong:** Tokens cannot be revoked. If leaked, they're valid for 24h. The shared HS256 secret is used for both verification and signing, creating a single point of compromise.
**Do this instead:** Implement Supabase Auth's `admin.generateLink()` for token generation with proper session management.

## Error Handling

**Strategy:** HTTP exceptions for API layer, try/catch in routes wrapping service calls.

**Patterns:**
- API layer: `raise HTTPException(status_code=404, detail="...")` in route handlers
- Service layer: `HTTPException` raised from services on auth errors, not-found, validation
- Agent layer: `AgentDelegationResult` with result/error fields for graceful agent failure handling
- Root exception handler: FastAPI default (no custom exception handlers detected)

## Cross-Cutting Concerns

**Logging:** Structured JSON logging via `logging.getLogger("psicosecretary")` with HTTP middleware logging method, path, status code, duration (`backend/app/main.py`). Agent operations log via `logging.getLogger(__name__)`.

**Validation:** Pydantic model validation for all data. `validate_cpf_algo()` and `validate_cnpj_algo()` in models for Brazilian tax IDs.

**Authentication:** Dual-path JWT verification (`backend/app/services/auth.py`). ES256 via Supabase JWKS for email login. HS256 fallback with `SUPABASE_JWT_SECRET`. Custom HS256 for WhatsApp OTP. `get_current_user()` FastAPI dependency.

**Authorization:** RBAC scattered through route handlers: `is_owner`, `is_accountant`, `resolve_tenant_id()`, `resolve_finance_scope_for_user()`.

**Rate Limiting:** `enforce_rate_limit()` in `backend/app/services/rate_limiter.py`. Applied to WhatsApp OTP endpoints (5/hour per number, 20/hour per IP).

---

*Architecture analysis: 2026-06-02*
