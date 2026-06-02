# PsicoSecretary Full-Stack Architecture

**Analysis Date:** 2026-06-01
**Branch:** gsd/v1.0-milestone
**Status:** Phase 4 complete, Phase 5 pending

---

## 1. Technology Stack (Summary)

| Layer | Technology | Version |
|---|---|---|
| Backend runtime | Python | ^3.10 |
| Backend framework | FastAPI | ^0.109.0 |
| ASGI server | Uvicorn | ^0.27.0 |
| Database | PostgreSQL (Supabase) | 15.x |
| ORM/Client | supabase-py | (service_role key) |
| Auth | Supabase Auth + Custom JWT | ES256/HS256 |
| Frontend framework | Vue 3 | ^3.5.24 |
| Routing | vue-router | ^4.6.4 |
| State management | Vue composables (no Pinia/Vuex) | - |
| CSS framework | Tailwind CSS | ^4.1.18 |
| UI library | Reka UI (Radix port) | ^2.8.0 |
| Build tool | Vite | ^7.2.4 |
| Package manager (frontend) | pnpm | - |
| Package manager (backend) | Poetry | - |
| AI Agent framework | Agno (formerly Phidata) | ^2.4.7 |
| Payment processor | ASAAS | External API |
| WhatsApp provider | Evolution API | External API |
| PWA | vite-plugin-pwa | ^1.2.0 |

---

## 2. Project Structure

```
PsicoSecretary-/                         [Monorepo root]
├── backend/                             [Python FastAPI backend]
│   ├── app/
│   │   ├── main.py                      [FastAPI app factory, CORS, scheduler, router includes]
│   │   ├── api/                         [Route handlers]
│   │   │   ├── __init__.py              [Re-exports all routers]
│   │   │   ├── admin.py                 [Legacy monolithic admin (WhatsApp auth-instance)]
│   │   │   ├── admin/                   [13 admin sub-routers (most dormant)]
│   │   │   ├── finance/                 [4 finance sub-routers (records, recurring, accountant, mock)]
│   │   │   ├── chat/                    [2 chat sub-routers (main, onboarding)]
│   │   │   ├── auth_public.py           [WhatsApp OTP auth endpoints]
│   │   │   ├── patients.py              [Patient CRUD]
│   │   │   ├── appointments.py          [Appointment CRUD]
│   │   │   ├── psychologists.py         [Psychologist profile/permissions]
│   │   │   ├── whatsapp.py              [WhatsApp message endpoints]
│   │   │   ├── finance.py               [Monolithic finance (deprecated)]
│   │   │   ├── invitations.py           [Patient invitations]
│   │   │   ├── billing.py               [Subscription billing]
│   │   │   ├── asaas_webhooks.py         [ASAAS payment webhooks]
│   │   │   ├── ai.py                    [AI assistant endpoints (dormant)]
│   │   │   ├── clinical_ai.py           [Clinical AI (dormant)]
│   │   │   ├── feedback.py              [Feedback (dormant)]
│   │   │   ├── usage.py                 [Usage tracking (dormant)]
│   │   │   ├── supervision.py           [Supervision (dormant)]
│   │   │   ├── accountants_public.py    [Accountant public (dormant)]
│   │   │   ├── webhooks.py              [General webhooks (dormant)]
│   │   │   └── attendance.py            [Attendance (dormant)]
│   │   ├── services/                    [Business logic layer]
│   │   │   ├── auth.py                  [JWT verification, role resolution (16.5KB)]
│   │   │   ├── supabase.py              [Supabase client singleton (service_role)]
│   │   │   ├── whatsapp_service.py      [Evolution API client (11.4KB)]
│   │   │   ├── whatsapp_dispatcher.py   [Outbox processing, retry queue (17.9KB)]
│   │   │   ├── asaas.py                 [ASAAS payment gateway client (8.0KB)]
│   │   │   ├── feature_access.py        [Feature grants resolution]
│   │   │   ├── approval_manager.py      [Human-in-the-loop approvals]
│   │   │   ├── avatar_resolver.py       [Avatar URL resolution (5.1KB)]
│   │   │   ├── clinical_ai.py           [Clinical AI (15.8KB)]
│   │   │   ├── usage_tracker.py         [Usage tracking (16.4KB)]
│   │   │   ├── health_check.py          [Evolution API health check]
│   │   │   ├── rate_limiter.py          [Rate limiting]
│   │   │   ├── agent_manager.py         [Agent lifecycle]
│   │   │   ├── agent_action_executor.py [Agent action execution]
│   │   │   ├── placeholder_engine.py    [Message template engine]
│   │   │   ├── mock_payments.py         [Payment simulation for dev]
│   │   │   ├── firebase.py              [Firebase legacy compat (220B)]
│   │   │   └── pgmq_worker.py           [PGMQ queue worker]
│   │   ├── models/                      [Pydantic models by domain]
│   │   │   ├── __init__.py              [Deprecation notice, re-exports all]
│   │   │   ├── base.py                  [BaseIDModel, UIPreferences, AIUIPermissions]
│   │   │   ├── psychologist.py          [Psychologist models]
│   │   │   ├── patient.py               [Patient models]
│   │   │   ├── appointments.py          [Appointment models]
│   │   │   ├── finance.py               [Financial record models]
│   │   │   ├── clinical.py              [Clinical note models]
│   │   │   ├── supervision.py           [Supervision models]
│   │   │   ├── ai.py                    [AI usage models]
│   │   │   └── schemas.py               [Legacy monolithic schemas (34.7KB)]
│   │   └── agents/                      [AI agent system]
│   │       ├── secretary.py             [Main secretary agent (21KB)]
│   │       ├── orchestrator.py          [Agent orchestration]
│   │       ├── base_orchestrator.py     [Base orchestrator class]
│   │       ├── agno_tools.py            [Agno tool definitions]
│   │       ├── hooks.py                 [Agent lifecycle hooks]
│   │       ├── prompts.py               [System prompts]
│   │       ├── tool_schemas.py          [Tool JSON schemas]
│   │       ├── specialized/             [Domain-specific agents]
│   │       │   ├── clinical.py
│   │       │   ├── finance.py
│   │       │   ├── patient_care.py
│   │       │   └── scheduling.py
│   │       └── tools/                   [Agent tool implementations]
│   │           ├── scheduler.py         [Appointment scheduling (10KB)]
│   │           ├── patients.py          [Patient management (6.5KB)]
│   │           ├── financial.py         [Financial operations]
│   │           ├── memory.py            [Agent memory (4.7KB)]
│   │           ├── knowledge.py         [Knowledge base (3.4KB)]
│   │           ├── whatsaap.py          [WhatsApp messaging]
│   │           ├── invitations.py       [Patient invitations]
│   │           ├── bridge.py            [Bridge to FastAPI endpoints]
│   │           └── action_helpers.py    [Action helper utilities]
│   ├── pyproject.toml                   [Poetry config]
│   └── .env                             [Environment variables (never read)]
│
├── frontend/                            [Vue 3 + TypeScript frontend]
│   ├── src/
│   │   ├── main.ts                      [App entry point]
│   │   ├── App.vue                      [Root component]
│   │   ├── router/index.ts              [Vue Router config + auth guard]
│   │   ├── views/                       [40 page components]
│   │   ├── components/                  [11 domain directories]
│   │   │   ├── ui/                      [Shadcn-vue-like UI primitives]
│   │   │   ├── layout/                  [Navbar, PerspectiveSwitcher]
│   │   │   ├── auth/                    [LogoutOverlay]
│   │   │   ├── agenda/                  [Calendar, AppointmentForm, AvailabilityManager]
│   │   │   ├── finance/                 [BillingSummary, PaymentHistory, dashboards]
│   │   │   ├── patient/                 [PatientChat]
│   │   │   ├── assistant/               [ChatWidget, AIAvatar, orb/ visualizations]
│   │   │   ├── settings/                [MessageTemplateEditor, WhatsAppNotificationToggles]
│   │   │   ├── integrations/            [WhatsappSettings]
│   │   │   ├── onboarding/              [BioAIGenerator]
│   │   │   └── supervision/             [RequestsBoard, SupervisorCatalog]
│   │   ├── composables/                 [18 Vue composables]
│   │   │   ├── useAuth.ts               [Auth state + supabase.auth methods]
│   │   │   ├── usePerspective.ts        [Role-based perspective management]
│   │   │   ├── useUIPreferences.ts      [UI density, sidebar, preferences]
│   │   │   ├── useAppointments.ts       [Appointment CRUD]
│   │   │   ├── useFinance.ts            [Financial data]
│   │   │   ├── useChat.ts               [AI chat interactions]
│   │   │   ├── useAssistant.ts          [Assistant state]
│   │   │   ├── useFeatureAccess.ts      [Feature gate checks]
│   │   │   └── useWhatsAppSettings.ts   [WhatsApp configuration]
│   │   ├── services/                    [API client layer]
│   │   │   ├── api.ts                   [HTTP client (fetch-based, auto-auth headers)]
│   │   │   ├── supabase.ts              [Supabase JS client (single instance)]
│   │   │   ├── clientStorage.ts         [sessionStorage + localStorage abstraction]
│   │   │   ├── whatsapp.ts              [WhatsApp-specific API calls]
│   │   │   ├── firebase.ts              [Firebase legacy (dormant)]
│   │   │   └── pwaUpdate.ts             [PWA update notification]
│   │   └── config/perspectiveAccess.ts  [Route-per-perspective whitelist]
│   ├── package.json                     [pnpm workspace]
│   ├── vite.config.ts                   [Vite + Vue + Tailwind + PWA]
│   └── tsconfig.json                    [TypeScript config with @/ alias]
│
├── supabase/                            [Supabase local dev]
│   ├── config.toml                      [API port, DB port, schemas: public + graphql_public]
│   ├── migrations/                      [26 SQL migration files]
│   └── seed.sql                         [Seed data]
│
└── .planning/                           [GSD workflow artifacts]
```

---

## 3. Architecture Overview

### 3.1 Pattern: Classic Three-Layer Monolith + RPC Sub-Layer

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                                 │
│                                                                     │
│  Vue 3 SPA ──── Vue Router ──── Composables ──── API Client        │
│  (sessionStorage + localStorage)                 (fetch + Bearer)   │
└──────────────────────┬──────────────────────────────────────────────┘
                       │ HTTP (JSON)
                       ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       API LAYER (FastAPI)                           │
│                                                                     │
│  auth_public.py ── GET /POST ── router                             │
│  (WhatsApp OTP)   │                                                 │
│                    ├── public routes (no auth)                       │
│                    │   /auth/*, /, /health, /webhooks/asaas         │
│                    ├── auth-protected routes                         │
│                    │   /patients, /appointments, /finance, etc.      │
│                    └── admin routes (auth + role-check)             │
│                                                                     │
│  Dependencies injected via:                                         │
│    get_current_user() ──── Security(HTTPBearer)                     │
│    get_psychologist_id() ──── returns uid string                    │
│    is_owner() / is_accountant() ──── boolean guards                │
└──────────────────────┬──────────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     SERVICE LAYER                                   │
│                                                                     │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────────────┐     │
│  │ auth.py     │  │ supabase.py  │  │ whatasapp_service.py   │     │
│  │ JWT verify  │  │ DB client    │  │ Evolution API client   │     │
│  │ role detect │  │ singleton    │  │                        │     │
│  └─────────────┘  └──────────────┘  └────────────────────────┘     │
│                                                                     │
│  ┌──────────────┐  ┌─────────────┐  ┌────────────────────────┐     │
│  │ asaas.py     │  │ dispatcher  │  │ feature_access.py      │     │
│  │ payment GW   │  │ WhatsApp    │  │ feature grants/plan    │     │
│  └──────────────┘  │ outbox      │  └────────────────────────┘     │
│                    └─────────────┘                                  │
└──────────────────────┬──────────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    DATA LAYER (Supabase PostgreSQL)                 │
│                                                                     │
│  ┌───────────┐  ┌──────────┐  ┌────────────┐  ┌────────────────┐   │
│  │ public    │  │ auth     │  │ storage    │  │ graphql_public  │   │
│  │ schema    │  │ schema   │  │ buckets    │  │ schema          │   │
│  │ (26 migs) │  │ (managed │  │ (avatars)  │  │ (readonly)      │   │
│  └───────────┘  └──────────┘  └────────────┘  └────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

### 3.2 Key Characteristics

- **Monorepo** with two independent frontend/backend sub-projects
- **Stateless REST API** -- no WebSocket, no realtime (planned but not active)
- **Backend uses service_role key** -- bypasses RLS, relies on explicit `psychologist_id` filters
- **No ORM** -- direct supabase-py calls, raw SQL in migrations
- **Frontend uses composables (not Pinia/Vuex)** for state management
- **Auth is dual-path**: Supabase Auth for email, custom HS256 JWT for WhatsApp OTP
- **Background jobs** via APScheduler (whatsapp retry queue, reminders, health checks)
- **AI Agent system** via Agno (Phidata) with specialized sub-agents and tool functions

---

## 4. Backend Architecture Details

### 4.1 App Factory (`backend/app/main.py`)

The FastAPI application is created with explicit router registration:

```python
app = FastAPI(title="RorschApp API", version="0.1.0")
```

**Middleware stack:**
1. `CORSMiddleware` -- configured via `CORS_ALLOW_ORIGINS` env var + hardcoded defaults (localhost:5173, firebase domains)
2. `@app.middleware("http")` -- request logging (method, path, status, duration)

**Router registration order in main.py:**
1. `patient_router` -- from `app.api.patients`
2. `appointment_router` -- from `app.api.appointments`
3. `chat_router` -- from `app.api.chat`
4. `whatsapp_router` -- from `app.api.whatsapp`
5. `psychologist_router` -- from `app.api.psychologists`
6. `finance_router` -- from `app.api.finance`
7. `finance_records_router` -- from `app.api.finance.records`
8. `finance_recurring_router` -- from `app.api.finance.recurring`
9. `finance_accountant_router` -- from `app.api.finance.accountant`
10. `finance_mock_router` -- from `app.api.finance.mock`
11. `billing_router` -- from `app.api.billing`
12. `asaas_webhooks_router` -- from `app.api.asaas_webhooks`
13. `auth_public_router` -- from `app.api.auth_public`
14. `admin_router` -- from `app.api.admin`

**17 dormant sub-routers are commented out** in main.py (disabled 2026-05-30).

**Background jobs (APScheduler):**
- Health check: every 8 hours (if EVOLUTION_API_URL configured)
- WhatsApp retry queue: every 1 minute (configurable via `WHATSAPP_OUTBOX_RETRY_INTERVAL_MINUTES`)
- WhatsApp reminders: every 15 minutes (`check_whatsapp_reminders`)

### 4.2 Route Modules (8,792 total lines)

| Module | Lines | Status |
|---|---|---|
| `finance.py` (monolithic) | 2,065 | Active (being modularized) |
| `supervision.py` | 1,214 | Dormant |
| `whatsapp.py` | 752 | Active |
| `patients.py` | 692 | Active |
| `psychologists.py` | 685 | Active |
| `chat.py` | 634 | Active |
| `auth_public.py` | 523 | Active |
| `invitations.py` | 361 | Active (but imports dormant in main.py) |
| `appointments.py` | 121 | Active |
| `billing.py` | 79 | Active |
| `asaas_webhooks.py` | 44 | Active |
| `admin.py` (legacy) | 191 | Active (WhatsApp auth-instance only) |
| `admin/` (package) | various | Dormant (13 sub-routers, 1 active _shared.py) |
| `ai.py`, `clinical_ai.py`, etc. | various | Dormant |

### 4.3 Service Layer (38 services)

**Core (always loaded):**
- `auth.py` (16.5KB) -- JWT verification, role resolution, tenant scoping
- `supabase.py` -- Singleton supabase-py client using `SUPABASE_SERVICE_ROLE_KEY`
- `whatsapp_service.py` (11.4KB) -- Evolution API HTTP client
- `whatsapp_dispatcher.py` (17.9KB) -- Outbox processing, retry queue, dead-letter, idempotency
- `whatsapp_errors.py` -- Error message extraction/humanization
- `whatsapp_instance.py` -- Instance management
- `asaas.py` (8.0KB) -- ASAAS payment API client
- `health_check.py` -- Evolution API health monitoring
- `feature_access.py` -- Feature grant resolution with plan fallback
- `approval_manager.py` -- Human-in-the-loop approval workflow
- `agent_action_executor.py` -- Agent tool execution
- `placeholder_engine.py` -- WhatsApp message template substitution
- `rate_limiter.py` -- Rate limiting helpers
- `avatar_resolver.py` (5.1KB) -- Avatar URL resolution service
- `firebase.py` (220B) -- Minimal Firebase compat shim

**Agent-related:**
- `agent_manager.py` -- Agent lifecycle management
- `agentos.py` -- Agent OS configuration
- `agno_knowledge.py` (9.0KB) -- Knowledge base integration
- `ai_execution.py` -- AI execution pipeline
- `ai_model_factory.py` -- AI model instantiation
- `model_router.py` -- AI model routing logic
- `orb_branding.py` (14KB) -- Orb visual branding
- `parallel_tool_executor.py` (10KB) -- Parallel tool execution
- `pgmq_worker.py` (4.4KB) -- PGMQ queue worker
- `context_cache.py` (9.5KB) -- Context caching for AI

**Domain-specific:**
- `clinical_ai.py` (15.8KB) -- AI-assisted clinical notes
- `usage_tracker.py` (16.4KB) -- Usage metrics
- `bio_generator.py` -- Bio generation
- `calendar_links.py` -- Calendar link generation
- `email_service.py` -- Email sending
- `embedding_service.py` -- Vector embeddings
- `webpush_service.py` -- Web push notifications
- `supervision_privacy_guard.py` -- Supervision data privacy
- `supervision_profile_prefill.py` -- Supervision profile defaults
- `mock_payments.py` (13KB) -- Payment simulation

### 4.4 Auth System (`backend/app/services/auth.py`)

**Two authentication paths:**

1. **Email Auth (Supabase Auth):**
   - User signs in via Supabase Auth frontend SDK
   - JWT is ES256-signed by Supabase Auth server
   - Backend verifies via JWKS endpoint (`SUPABASE_URL/auth/v1/.well-known/jwks.json`)
   - Falls back to HS256 with `SUPABASE_JWT_SECRET` if JWKS fails
   - Requires `aud: "authenticated"` and `sub`, `exp` claims

2. **WhatsApp OTP (Custom):**
   - 6-digit OTP sent via Evolution API through WhatsApp
   - OTP stored in `auth_phone_otps` table with hash (SHA-256 + salt)
   - TTL: 10 minutes
   - On verification, creates custom HS256 JWT with `SUPABASE_JWT_SECRET`
   - Identity stored in `auth_phone_identities` table
   - **Security limitation:** No refresh token, no revocation, 24h TTL

**Role Resolution:**
- Owner: email in `OWNER_EMAILS_CSV` (env) + hardcoded defaults
- Accountant: `app_metadata.role` or custom claims from JWT
- Psychologist: default fallback
- `get_roles_for_user()` -- Normalized role list from bootstrap + JWT claims
- `resolve_tenant_id()` -- Returns psychologist_id scoped to user's role
- `resolve_finance_scope_for_user()` -- Finance-specific tenant scoping

**Development bypasses:**
- `MOCK_AUTH=1` + non-production env: returns hardcoded uid/email
- `ALLOW_INSECURE_AUTH=1`: additional bypass
- Both **explicitly blocked in production** (returns 500)

### 4.5 Model Layer (`backend/app/models/`)

Domain-organized Pydantic models. A legacy `schemas.py` (34.7KB) exists but is deprecated. The `__init__.py` emits a `DeprecationWarning` when importing from `schemas.py`.

**Model files (8 domain modules):**
- `base.py` -- `BaseIDModel` (UUID id + created_at), `UIPreferences`, `AIUIPermissions`
- `psychologist.py` -- Psychologist, PsychologistSettings, PsychologistSubscription
- `patient.py` -- Patient, PatientCreate, InvitationRegister
- `appointments.py` -- Appointment, AppointmentCreate, status constants, Invitation
- `finance.py` -- FinancialRecord, RecurringExpense, PatientBalance, type constants
- `clinical.py` -- EvolutionNote, PatientFollowUp, PreConsultationReport
- `supervision.py` -- SupervisionRequest, SupervisionSession, CaseBrief
- `ai.py` -- AIUsageLog, AIToolCall, HLApprovalTask

### 4.6 Agent System (`backend/app/agents/`)

Built on **Agno (formerly Phidata)**, the AI agent system includes:

- **secretary.py** (21KB) -- Main secretary agent, the primary AI interface
- **orchestrator.py** + **base_orchestrator.py** -- Agent orchestration with specialized sub-agent dispatch
- **specialized/** -- 4 domain agents: scheduling, finance, clinical, patient_care
- **tools/** -- 9 tool modules mapping to backend operations:
  - `scheduler.py` (10KB) -- Appointment scheduling logic
  - `patients.py` (6.5KB) -- Patient CRUD operations
  - `financial.py` -- Financial operations
  - `memory.py` (4.7KB) -- Agent conversation memory
  - `knowledge.py` (3.4KB) -- Knowledge base queries
  - `whatsapp.py` -- WhatsApp message sending
  - `invitations.py` -- Patient invitation management
  - `bridge.py` -- Bridge to FastAPI endpoint handlers
  - `action_helpers.py` -- Shared action utilities
- **agno_tools.py** (9.7KB) -- Agno framework tool definitions
- **hooks.py** (4.6KB) -- Agent lifecycle hooks
- **prompts.py** -- System prompts

---

## 5. Frontend Architecture Details

### 5.1 Route Structure (`frontend/src/router/index.ts`)

**Lazy-loaded views** using dynamic imports. Routes are organized as:

**Active routes (11):**
- `/` -- LandingPage (public)
- `/patients`, `/pacientes` -- Patients
- `/patients/:id` -- PatientDetails
- `/finance`, `/financeiro` -- Finance
- `/records` -- Records
- `/settings`, `/ajustes`, `/configuracoes` -- Settings
- `/agenda`, `/calendario` -- Agenda
- `/login` -- Login
- `/admin/integrations` -- AdminIntegrations
- `/admin/webhook-log` -- AdminWebhookLog
- `/:pathMatch(.*)*` -- 404 catch-all (redirects to `/`)

**Dormant routes (29, commented out):** Dashboard, Accountant, Subscription, Docs, Onboarding, Patient views, Curator, Admin panels (overview, operations, ai, billing, etc.), Supervision, Patient finance views.

### 5.2 Navigation Guard (`router.beforeEach`)

1. Checks `authUser` reactive ref (from `useAuth.ts`)
2. If no local user, gets session from `supabase.auth.getSession()`
3. Public routes skip auth
4. Unauthenticated users redirected to `/login`
5. Unverified email users signed out + redirected to `/login?verify=1`
6. Logged-in users on `/login` redirected to `/agenda`
7. On authenticated access:
   - Fetches permissions from `/psychologists/permissions`
   - Resolves perspective via `resolveGuardPerspective()` + `perspectiveAccess.ts`
   - Redirects if route not allowed for perspective
   - Checks setup completion (dormant onboarding redirect)

### 5.3 Perspective System

**4 perspectives:** `owner`, `psychologist`, `patient`, `accountant`

**Resolution flow:**
1. Check sessionStorage for user-chosen perspective
2. Check UI preferences (localStorage)
3. Fall back: owner > psychologist (if owner), psychologist otherwise
4. Accountant-only users (non-owner with accountant role) default to `accountant`

**Route whitelisting** (`config/perspectiveAccess.ts`):
- Owner: all active routes
- Psychologist: agenda, patients, finance, records, settings
- Patient: **dormant** (empty whitelist)
- Accountant: **dormant** (empty whitelist)

### 5.4 State Management Pattern

**No Pinia/Vuex.** State is managed through Vue composables that share module-level reactive refs:

```typescript
// useAuth.ts pattern — shared module-level state
export const user = ref<User | null>(null)
export const isAuthLoading = ref(true)

supabase.auth.onAuthStateChange((_event, session) => {
  user.value = session?.user ?? null
  isAuthLoading.value = false
})
```

This pattern allows the `authUser` ref to be imported directly in `router/index.ts` without needing a composable instance.

**Key composables (18 total):**
- `useAuth.ts` -- Auth state, signIn/signUp/logout, token retrieval
- `usePerspective.ts` -- Perspective management (owner/psychologist/patient/accountant), permission state
- `useUIPreferences.ts` -- UI density, sidebar collapse, preferred perspective
- `useAppointments.ts` -- Appointment CRUD
- `useChat.ts` -- AI chat interactions
- `useFinance.ts` -- Financial data operations
- `useAssistant.ts` -- Assistant orb state
- `useFeatureAccess.ts` -- Feature gate checking
- `useWhatsAppSettings.ts` -- WhatsApp configuration
- `useTemplates.ts` -- Message template management
- `useRecords.ts` -- Records management
- `useMagneticTooltip.ts` -- Custom tooltip behavior

### 5.5 API Client Layer

**`services/api.ts`:** A fetch-based HTTP client that:
- Reads `VITE_API_URL` env var (defaults to `http://localhost:8000` in dev)
- Auto-injects `Authorization: Bearer <token>` from `supabase.auth.getSession()`
- Provides `get`, `post`, `put`, `patch`, `delete` methods
- Parses responses as JSON; throws structured errors

**`services/supabase.ts`:** Single Supabase JS client instance, configured from `VITE_SUPABASE_URL` (default: `http://localhost:54321`) and `VITE_SUPABASE_ANON_KEY`.

**`services/clientStorage.ts`:** Abstraction over `sessionStorage` + `localStorage` with keys defined in `APP_STORAGE_KEYS`. Used for perspective preference, auth token, and UI state persistence.

### 5.6 Auth Flow (Frontend-Backend)

**Email auth:**
```
1. User → supabase.auth.signInWithPassword(email, password)
2. Supabase Auth → returns ES256 JWT
3. Frontend stores session (Supabase JS SDK handles this)
4. API calls → api.ts injects Bearer token
5. Backend → auth.py verifies JWT (JWKS → ES256, fallback HS256)
6. Backend → resolves role from email + JWT claims
```

**WhatsApp OTP auth:**
```
1. POST /auth/whatsapp-code → backend generates 6-digit code
2. Backend → sends code via Evolution API WhatsApp
3. Backend → stores OTP hash in auth_phone_otps table
4. POST /auth/whatsapp-verify → backend verifies code
5. Backend → creates/updates auth_phone_identities
6. Backend → generates custom HS256 JWT (24h TTL, no refresh)
7. Frontend → supabase.auth.setSession() with the custom token
```

**Development bypass:**
```
MOCK_AUTH=1 (non-production only):
  Backend returns hardcoded uid: 2aeb61ac-da77-4496-bc8f-bfdba092623b
  email: julio.cezar777@gmail.com
```

---

## 6. Database Architecture (Supabase PostgreSQL)

### 6.1 Schema

**Exposed schemas** (from `supabase/config.toml`): `public`, `graphql_public`

**26 migrations** applied (00001 to 00026):

| Migration | Content |
|---|---|
| 00001 | Initial schema |
| 00002 | `psychologists` table |
| 00003 | `patients` table |
| 00004 | `appointments` table |
| 00005 | `financial_records` table |
| 00006 | `recurring_expenses` table |
| 00007 | `patient_balances` table |
| 00008 | `invitations` table |
| 00009 | `audit_logs` table |
| 00010 | Alter appointments add timerange |
| 00011 | WhatsApp tables (outbox, instances, templates, OTPs, identities) |
| 00012 | `clinical_notes` table |
| 00013 | Supervision tables |
| 00014 | Admin system tables |
| 00015 | AI infrastructure tables |
| 00016 | `patient_follow_ups` table |
| 00017 | `notifications` table |
| 00018 | `notification_subscriptions` table |
| 00019 | Agent feedback tables |
| 00020 | Firebase cleanup tables |
| 00021 | Fix RLS policies |
| 00022 | `agent_jobs` table |
| 00023 | Psychologist avatar columns |
| 00024 | Make outbox psychologist_id nullable |
| 00025 | Fix WhatsApp auth trigger |
| 00026 | Fix handle_new_user empty email |

### 6.2 Key Tables

- **`psychologists`** -- Tenants (each psychologist is a tenant), linked to Supabase Auth users via `id`
- **`patients`** -- Patients per psychologist, with phone, email, notification preferences
- **`appointments`** -- Calendar events with status, timerange, type labels
- **`financial_records`** -- Revenue/expense records with ASAAS transaction links
- **`recurring_expenses`** -- Recurring costs with amount history
- **`patient_balances`** -- Patient balance tracking
- **`whatsapp_outbox`** -- Message queue with retry/dead-letter (idempotency_key)
- **`whatsapp_instances`** -- Evolution API instance configs per tenant
- **`message_templates`** -- WhatsApp message templates per psychologist
- **`auth_phone_otps`** -- OTP codes for WhatsApp auth (SHA-256 hashed)
- **`auth_phone_identities`** -- Phone-to-user mappings for WhatsApp auth
- **`chat_messages`** -- AI chat messages
- **`feature_grants`** -- Per-tenant feature overrides with expiry
- **`system_health`** -- Evolution API health status
- **`agent_jobs`** -- Queue for agent background jobs
- **`audit_logs`** -- System audit trail

### 6.3 Access Pattern

The backend uses `SUPABASE_SERVICE_ROLE_KEY` which **bypasses RLS**. All queries must include explicit `psychologist_id` filters for tenant isolation. This is documented in the service file docstring:

```python
def get_supabase_client() -> Client:
    """...service_role key bypasses RLS, so all queries MUST include
    explicit psychologist_id filter for tenant isolation (Pitfall 3)."""
```

---

## 7. Active vs Dormant Modules

As of 2026-05-30, a major cleanup disabled many modules. Dormant modules are commented out in `main.py`, `router/index.ts`, and `perspectiveAccess.ts`.

### 7.1 Active Modules

| Domain | Backend | Frontend | Database |
|---|---|---|---|
| **Agenda** | `appointments.py` | `Agenda.vue`, `AgendaCalendar.vue`, `AppointmentForm.vue` | `appointments` |
| **Patients** | `patients.py` | `Patients.vue`, `PatientDetails.vue` | `patients` |
| **Finance** | `finance/` package | `Finance.vue`, `Records.vue`, `BillingSummary.vue` | `financial_records`, `recurring_expenses` |
| **Chat** | `chat/` package | `ChatWidget.vue` | `chat_messages` |
| **WhatsApp** | `whatsapp.py` | `WhatsappSettings.vue` | `whatsapp_outbox`, `whatsapp_instances` |
| **Auth** | `auth_public.py` | `Login.vue`, `LogoutOverlay.vue` | `auth_phone_otps`, `auth_phone_identities` |
| **Admin** (minimal) | `admin.py` (legacy), `admin/_shared.py` | `AdminIntegrations.vue`, `AdminWebhookLog.vue` | admin tables |
| **Psychologists** | `psychologists.py` | `Settings.vue` | `psychologists` |

### 7.2 Dormant Modules

| Domain | Backend | Frontend | Notes |
|---|---|---|---|
| **Dashboard** | - | `Dashboard.vue` | Route + import commented out |
| **Supervision** | `supervision.py` (1,214 lines) | `SupervisionHub.vue`, `RequestsBoard.vue` | Full feature dormant |
| **Clinical Notes** | `clinical_ai.py` (97 lines API) | - | Backend service still active? |
| **AI Endpoints** | `ai.py`, `clinical_ai.py` | `AdminAIInsights.vue`, etc. | Agent system still active |
| **Admin Sub-routers** | `admin/*.py` (13 files) | `AdminDashboard.vue` + 12 views | All commented out in main.py |
| **Onboarding** | `admin/onboarding.py` | `Onboarding.vue` | Setup wizard dormant |
| **Accountant** | `accountants_public.py` | `AccountantDashboard.vue` | Dormant |
| **Billing** | `admin/billing.py` | `Subscription.vue` | Admin billing mgmt dormant |
| **Invitations** | `invitations.py` (361 lines) | `PatientInvitation.vue` | Router imported in main.py |
| **Patient Views** | - | `PatientAgenda.vue`, `PatientPayments.vue` | 5+ patient views dormant |
| **Feedback** | `feedback.py` | - | Dormant |
| **Usage** | `usage.py` | `UsageStatement.vue` | Dormant |
| **Attendance** | `attendance.py` | - | Dormant |

---

## 8. External Integrations

### 8.1 Supabase
- **Auth**: JWT-based authentication (ES256 via JWKS for email, HS256 custom for WhatsApp)
- **Database**: PostgreSQL via supabase-py (service_role key)
- **Storage**: Planned for avatar uploads (avatars stored as Supabase URLs)
- **Realtime**: Not in use (disabled/dormant)

### 8.2 Evolution API (WhatsApp Provider)
- **Service**: `whatsapp_service.py` (11.4KB) -- HTTP client
- **Auth**: API key per instance, stored in `whatsapp_instances` table
- **Features**: Message send, QR code management, instance creation
- **Health check**: `health_check.py` + `system_health` table
- **Configuration**: `EVOLUTION_API_URL`, `EVOLUTION_API_KEY`

### 8.3 ASAAS (Payment Gateway)
- **Service**: `asaas.py` (8.0KB) -- Payment API client
- **Webhooks**: `asaas_webhooks.py` (44 lines) -- `/webhooks/asaas` endpoint
- **Features**: Payment processing, subscription billing
- **Dev mode**: `mock_payments.py` (13KB) for local development

### 8.4 OpenAI
- **Usage**: Through Agno framework for AI agents
- **Key**: Via `AGNO_API_KEY` or `OPENAI_API_KEY`

### 8.5 Firebase (Legacy)
- **Service**: `firebase.py` (220B) -- Shims for Firestore emulator detection
- **Status**: In migration to Supabase; minimal active code
- **Tables**: `firebase_cleanup_tables` in migration 00020

### 8.6 Web Push
- **Service**: `webpush_service.py` (2.3KB) -- pywebpush for browser notifications
- **Table**: `notification_subscriptions`

---

## 9. Architectural Constraints and Anti-Patterns

### 9.1 Service Role Key Bypasses RLS
- The backend uses `SUPABASE_SERVICE_ROLE_KEY` which bypasses Row-Level Security.
- Tenant isolation depends entirely on explicit `psychologist_id` filters in every query.
- This is documented as "Pitfall 3" and requires vigilance.

### 9.2 Dual Auth Paths
- Two separate authentication flows (Supabase Auth ES256 + Custom HS256) increases complexity.
- WhatsApp OTP tokens cannot be refreshed or revoked (24h TTL).
- The `auth_public.py` notes explicitly: "There is no way to revoke sessions generated this way."

### 9.3 Monolithic Route Files
- `finance.py` is 2,065 lines (being refactored into `finance/` package).
- `supervision.py` is 1,214 lines (dormant).
- `schemas.py` is 34.7KB (deprecated, being split into domain modules).

### 9.4 Dynamic Import Fragility
- `admin/__init__.py` uses `importlib.util.spec_from_file_location` to load legacy `admin.py`.
- Documented as `FIXME(FRAGILE)` in the source code.

### 9.5 No Dedicated State Management Library
- The frontend uses shared module-level refs instead of Pinia/Vuex.
- This works for simple cases but becomes harder to maintain as complexity grows.

### 9.6 Dormant Commented-Out Code
- 17 backend routers, 29 frontend routes, and entire page/component trees are commented out rather than deleted.
- Risk: stale code that diverges from active codebase.

---

## 10. Configuration and Environment

### 10.1 Critical Env Vars

| Variable | Purpose | Required |
|---|---|---|
| `SUPABASE_URL` | Supabase project URL | Yes |
| `SUPABASE_SERVICE_ROLE_KEY` | Backend DB access (bypasses RLS) | Yes |
| `SUPABASE_JWT_SECRET` | JWT verification + WhatsApp token generation | Yes |
| `EVOLUTION_API_URL` | WhatsApp provider base URL | For WhatsApp |
| `EVOLUTION_API_KEY` | WhatsApp provider API key | For WhatsApp |
| `ASAAS_API_KEY` | Payment gateway | For payments |
| `CORS_ALLOW_ORIGINS` | Additional CORS origins | Optional |
| `OWNER_EMAILS_CSV` | Bootstrap owner email list | Optional |
| `AUTH_OTP_SALT` | Salt for OTP code hashing | For WhatsApp auth |
| `AUTH_OTP_REQUIRE_CAPTCHA` | Enable Cloudflare Turnstile | Optional |
| `ENV` | `production` / `prod` disables dev bypasses | Optional |
| `MOCK_AUTH` | Development bypass (blocked in prod) | Dev only |

### 10.2 Development Setup

- **Backend**: `uvicorn app.main:app --reload` on `http://localhost:8000`
- **Frontend**: `pnpm dev` on `http://localhost:5173`
- **Supabase local**: `supabase start` on `http://localhost:54321`
- **Mock auth**: Set `MOCK_AUTH=1` and `ENV=development`

---

## 11. API Endpoint Map (Active)

| Method | Path | File | Auth |
|---|---|---|---|
| GET | `/` | `main.py` | No |
| GET | `/health` | `main.py` | No |
| GET | `/admin/system-health` | `main.py` | No |
| POST | `/auth/whatsapp-code` | `auth_public.py` | No |
| POST | `/auth/whatsapp-verify` | `auth_public.py` | No |
| * | `/patients/*` | `patients.py` | Bearer |
| * | `/appointments/*` | `appointments.py` | Bearer |
| * | `/psychologists/*` | `psychologists.py` | Bearer |
| * | `/finance/*` | `finance/` | Bearer |
| * | `/chat/*` | `chat/` | Bearer |
| * | `/whatsapp/*` | `whatsapp.py` | Bearer |
| * | `/billing/*` | `billing.py` | Bearer |
| POST | `/webhooks/asaas` | `asaas_webhooks.py` | No (webhook) |
| * | `/admin/*` | `admin.py` (legacy) | Bearer + admin |

---

*Architecture snapshot: 2026-06-01*
