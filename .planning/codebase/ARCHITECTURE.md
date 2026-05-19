<!-- refreshed: 2026-05-19 -->
# Architecture

**Analysis Date:** 2026-05-19

## System Overview

```text
┌─────────────────────────────────────────────────────────────────────┐
│                     CLIENT LAYER (Vue 3 SPA + PWA)                  │
├──────────────────────┬──────────────────────┬───────────────────────┤
│  Web App (Therapist) │   PWA (Patient)      │  Portal (Accountant)  │
│  `frontend/src/views/`│  `frontend/src/views/`│  `frontend/src/views/`│
└─────────┬────────────┴──────────┬───────────┴───────────┬───────────┘
          │                      │                       │
          ▼                      ▼                       ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      API LAYER (FastAPI Backend)                     │
│                        `backend/app/api/`                             │
│  Auth  │  Patients  │  Appointments  │  Finance  │  Admin  │  Chat   │
└────────┼────────────┼────────────────┼───────────┼─────────┼─────────┘
         │            │                │           │         │
         ▼            ▼                ▼           ▼         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     SERVICE LAYER (Business Logic)                   │
│                       `backend/app/services/`                          │
│  Firebase │ Auth │ ClinicalAI │ WhatsApp │ Billing │ AgentManager    │
└───────────┼──────┼────────────┼──────────┼─────────┼─────────────────┘
            │      │            │          │         │
            ▼      ▼            ▼          ▼         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        AI AGENT LAYER (Agno Teams)                   │
│                       `backend/app/agents/`                            │
│  Orchestrator  │  Scheduling  │  Clinical  │  Finance  │  PatientCare│
└────────────────┼──────────────┼────────────┼───────────┼──────────────┘
                 │              │            │           │
                 ▼              ▼            ▼           ▼
┌─────────────────────────────────────────────────────────────────────┐
│                  DATA / EXTERNAL LAYER                                 │
│  Firestore DB  │  Firebase Auth  │  WhatsApp API  │  OpenAI API      │
└────────────────┴────────────────┴────────────────┴──────────────────┘
```

## Component Responsibilities

| Component | Responsibility | File |
|-----------|----------------|------|
| FastAPI App | HTTP server, middleware, route mounting, background scheduler | `backend/app/main.py` |
| API Routers | Request handlers per domain (CRUD + business actions) | `backend/app/api/*.py` |
| Services | Business logic, external integrations, AI execution | `backend/app/services/*.py` |
| Pydantic Models | Domain models with validation, serialization, type safety | `backend/app/models/*.py` |
| FirebaseService | Firestore CRUD wrapper, audit logging | `backend/app/services/firebase.py` |
| Agent Orchestrator | Multi-agent coordination via Agno Teams | `backend/app/agents/orchestrator.py` |
| SecretaryOrchestrator | Main orchestrator for virtual secretary | `backend/app/agents/secretary.py` |
| Specialized Agents | Domain-specific AI agents (scheduling, clinical, finance, patient care) | `backend/app/agents/specialized/*.py` |
| Agent Tools | Actionable tool implementations (patients, scheduler, WhatsApp, etc.) | `backend/app/agents/tools/*.py` |
| Auth Service | Firebase token verification, RBAC, mock auth for dev | `backend/app/services/auth.py` |
| Vue 3 App | Client-side SPA with PWA support | `frontend/src/` |
| Vue Router | Client-side routing, navigation guards, perspective guard | `frontend/src/router/index.ts` |
| API Client | HTTP client to backend with Firebase auth integration | `frontend/src/services/api.ts` |
| Composables | Shared reactive state and logic | `frontend/src/composables/*.ts` |

## Pattern Overview

**Overall:** Modular monolith backend with domain-based routing, serving a Vue 3 SPA frontend. The backend follows a Router -> Service -> Model -> Data layer separation. AI functionality is encapsulated in an agent subsystem using the Agno Teams framework for multi-agent orchestration.

**Key Characteristics:**
- Domain-organized API routes using FastAPI `APIRouter` with domain prefixes
- Firestore NoSQL database as primary data store with Pydantic model mapping
- Firebase Auth for authentication with RBAC (owner, psychologist, patient, accountant)
- AI agents use a multi-agent pattern with a central orchestrator and specialized sub-agents
- Background scheduler (APScheduler) for periodic tasks (health checks, WhatsApp retry queue)
- Frontend is a single-page application with Vue 3 Composition API and TypeScript
- Frontend uses path alias `@` mapping to `frontend/src/`

## Layers

**API Layer:**
- Purpose: HTTP request handling, parameter validation, response formatting
- Location: `backend/app/api/`
- Contains: FastAPI router modules (one per domain), admin sub-routers
- Depends on: `app/services/` for business logic, `app/models/` for schemas, FastAPI Depends for auth
- Used by: Frontend SPA, external webhook callers

**Service Layer:**
- Purpose: Business logic, external integrations, AI execution, data access orchestration
- Location: `backend/app/services/`
- Contains: Service classes and functions (FirebaseService, ClinicalAI, WhatsAppService, AuthService, UsageTracker, AgentExecutor, etc.)
- Depends on: `app/models/` for typed data, external SDKs (firebase-admin, openai)
- Used by: API layer route handlers

**Model Layer:**
- Purpose: Type-safe data contracts with validation and serialization
- Location: `backend/app/models/`
- Contains: Domain-organized Pydantic models (base, patient, psychologist, appointments, clinical, finance, ai, supervision)
- Depends on: Pydantic
- Used by: API layer and Service layer

**Agent Layer:**
- Purpose: AI-powered multi-agent orchestration for the virtual secretary
- Location: `backend/app/agents/`
- Contains: Orchestrator, specialized agents (scheduling, clinical, finance, patient_care), tools, model definitions, prompts
- Depends on: `app/services/` (ai_model_factory, ai_execution), Agno SDK, OpenAI
- Used by: Chat API route handler

**Frontend Application Layer:**
- Purpose: Client-side user interface
- Location: `frontend/src/`
- Contains: Views, components, composables, services, router, config, lib utilities
- Depends on: Vue 3, Vue Router, Firebase SDK, Tailwind CSS, Reka UI
- Used by: End users (therapists, patients, accountants, admins)

## Data Flow

### Primary Request Path

1. **Entry and authentication** — Frontend `api.ts` makes HTTP request to backend, attaching Firebase ID token via Authorization header. The `auth_public.py` or other public entry points skip auth. (`frontend/src/services/api.ts:1`, `backend/app/services/auth.py:27`)
2. **Route handling** — FastAPI route function in the API layer receives the request, extracts parameters, calls `get_current_user` dependency for auth. (`backend/app/api/patients.py:14`)
3. **Business logic** — Route handler calls service functions. Services interact with Firebase (`FirebaseService` CRUD via `firebase_service` singleton), AI models, or external APIs. (`backend/app/services/firebase.py:15`)
4. **Data access** — `FirebaseService` reads/writes to Firestore collections. Data is serialized/deserialized to/from Pydantic models. (`backend/app/services/firebase.py:33-54`)
5. **Response** — Route returns Pydantic model or dict, FastAPI serializes to JSON response.

### AI Agent Request Path

1. **Chat request** — Frontend sends message to chat API endpoint. (`backend/app/api/chat.py`)
2. **Orchestrator activation** — `SecretaryOrchestrator` is instantiated, creates an Agno Team with specialized agents. (`backend/app/agents/orchestrator.py:18`)
3. **Agent delegation** — Orchestrator delegates to specialized agents (SchedulingAgent, PatientCareAgent, FinanceAgent, ClinicalAgent). (`backend/app/agents/specialized/*.py`)
4. **Tool execution** — Agents use tools defined in `app/agents/tools/*.py` for actions (create patient, schedule appointment, send WhatsApp message). (`backend/app/agents/tools/`)
5. **Human approval loop** — Sensitive actions go through `approval_manager.py` which creates HL (human loop) approval tasks. (`backend/app/services/approval_manager.py`)
6. **Response** — Orchestrator returns structured result back to chat route.

### Background Job Flow

1. **Scheduler startup** — `APScheduler` jobs are registered in `main.py` based on env config. (`backend/app/main.py:123-157`)
2. **WhatsApp retry** — `whatsapp_dispatcher.process_retry_queue()` runs every N minutes to retry failed WhatsApp message sends. (`backend/app/services/whatsapp_dispatcher.py`)
3. **Health checks** — `health_service.perform_daily_check()` runs at 4/12/20 hour marks to verify Evolution API health.

**State Management:**
- Backend: Stateless HTTP requests; state lives in Firestore
- Frontend: Vue 3 `ref()`/`computed()` for local state, composables for shared state across components
- Auth state: Firebase `onAuthStateChanged` triggers auth user reactive ref in `useAuth` composable
- Perspective (role): Session storage + `usePerspective` composable

## Key Abstractions

**FirebaseService:**
- Purpose: Wraps Firestore CRUD operations with Pydantic model deserialization and audit logging
- Examples: `backend/app/services/firebase.py`
- Pattern: Singleton service class with generic CRUD methods (`create`, `get`, `update`, `delete`, `query`)

**Auth Service:**
- Purpose: Firebase ID token verification, RBAC checks (owner/psychologist/patient/accountant), mock auth for dev
- Examples: `backend/app/services/auth.py`
- Pattern: FastAPI `Depends` callable returning decoded token or psychologist ID

**SecretaryOrchestrator:**
- Purpose: Main AI orchestrator using Agno Teams for multi-agent coordination
- Examples: `backend/app/agents/orchestrator.py`
- Pattern: Creates a Team with specialized agents, delegates tasks based on user intent

**BaseOrchestrator:**
- Purpose: Base helper for multi-agent delegation with timeout, retry, and structured results
- Examples: `backend/app/agents/base_orchestrator.py`
- Pattern: Async delegation with `asyncio.wait_for`, returns `AgentDelegationResult` models

**ContextGatherer / ParallelToolExecutor:**
- Purpose: Parallel execution of multiple context-gathering operations
- Examples: `backend/app/services/parallel_tool_executor.py`
- Pattern: `asyncio.gather` with timeouts for concurrent tool calls

**BaseIDModel:**
- Purpose: Base Pydantic model with auto-generated UUID `id` and datetime timestamps
- Examples: `backend/app/models/base.py`
- Pattern: `pydantic.BaseModel` with `Field(default_factory=...)` for defaults

## Entry Points

**Backend Entry Point:**
- Location: `backend/app/main.py`
- Triggers: `uvicorn app.main:app` (via `python -m uvicorn` in Dockerfile, or `uvicorn` directly in dev)
- Responsibilities: Create FastAPI app, configure CORS, mount routers, start APScheduler, define root/health endpoints

**Frontend Entry Point:**
- Location: `frontend/index.html` (loads `src/main.ts`)
- Triggers: Browser load
- Responsibilities: Mount Vue app, initialize router, setup PWA auto-update, render root component

**Service Worker:**
- Location: `frontend/src/sw.ts`
- Triggers: PWA service worker lifecycle (via vite-plugin-pwa)
- Responsibilities: Cache management, offline support, PWA install

## Architectural Constraints

- **Threading:** FastAPI runs on ASGI (uvicorn) with async event loop. Background tasks use APScheduler's `AsyncIOScheduler`. All I/O operations are async (Firestore, HTTP calls, AI model calls)
- **Global state:** Module-level singletons in `backend/app/services/__init__.py` (firebase_service, usage_tracker, whatsapp_service, whatsapp_dispatcher, email_service, webpush_service, approval_manager, context_cache)
- **Multi-tenancy:** Data isolation via `tenant_id` / `psychologist_id` foreign key pattern; psychologists belong to tenants; patients belong to psychologists
- **Production security:** `MOCK_AUTH` and emulator bypasses are explicitly blocked in production via `_is_production_environment()` check in `backend/app/services/auth.py:19-25`

## Anti-Patterns

### Monolithic API Route Files

**What happens:** Several API route files are extremely large (e.g., `backend/app/api/admin.py` at 137KB, `backend/app/api/finance.py` at 75KB, `backend/app/api/supervision.py` at 44KB, `backend/app/api/psychologists.py` at 26KB).
**Why it's wrong:** Large route files violate single responsibility, are hard to test, and create merge conflicts. Business logic is sometimes mixed with request handling.
**Do this instead:** Split into domain sub-routers (as already started with `backend/app/api/admin/` and `backend/app/api/finance/` subdirectories). Apply the same pattern to all large route files.

### Mixed Service Patterns

**What happens:** Some services are classes instantiated as singletons (e.g., `whatsapp_service`, `firebase_service`), while others are function-based (e.g., `generate_bio`, `resolve_model_for_task`). Some mix both.
**Why it's wrong:** Inconsistent interface patterns make it harder for new developers to know how to call different services.
**Do this instead:** Standardize on class-based services with a consistent initialization pattern.

## Error Handling

**Strategy:** HTTP exceptions for API layer, custom error classes for service layer, try/catch in routes that wrap service calls.

**Patterns:**
- API layer: `raise HTTPException(status_code=404, detail="...")` in route handlers
- Service layer: Custom error classes like `AIExecutionDeadlineError`, `AIExecutionAttemptsExhaustedError`, `ClinicalAIUnavailableError`, `ClinicalAIResponseError`
- Agent layer: `AgentDelegationResult` with `ok` flag and `error` field for graceful agent failure handling
- Root exception handler: FastAPI default (no custom exception handlers detected)

## Cross-Cutting Concerns

**Logging:** Structured JSON logging via `logging.getLogger("psicosecretary")` with middleware that logs method, path, status code, and duration for every request (`backend/app/main.py:53-64`). Agent operations log via `logging.getLogger(__name__)`.
**Validation:** Pydantic model validation for all data entering the system. `validate_cpf_algo()` and `validate_cnpj_algo()` in base models for Brazilian tax IDs.
**Authentication:** JWT-based Firebase Auth tokens. `get_current_user()` FastAPI dependency verifies token and returns decoded claims. MOCK_AUTH bypass available in dev only.
**Authorization:** RBAC checks scattered through route handlers: `is_owner`, `is_accountant`, `get_psychologist_id()` in `backend/app/services/auth.py`.
**Rate Limiting:** `RateLimiter` service class in `backend/app/services/rate_limiter.py`.
**Audit:** `FirebaseService.log_action()` writes audit trail for all create/update/delete operations (`backend/app/services/firebase.py:47`).

---

*Architecture analysis: 2026-05-19*
