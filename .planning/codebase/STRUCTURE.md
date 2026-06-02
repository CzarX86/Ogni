# Codebase Structure

**Analysis Date:** 2026-06-01

## Directory Layout

```
PsicoSecretary-/
├── backend/                 # Python FastAPI backend (Supabase + Agno AI)
│   ├── app/
│   │   ├── main.py                   # FastAPI app factory, CORS, router includes, APScheduler
│   │   ├── api/                      # Route handlers (25 modules, ~8,792 total lines)
│   │   │   ├── __init__.py           # Central router re-export
│   │   │   ├── patients.py           # Patient CRUD (692 lines) — ACTIVE
│   │   │   ├── psychologists.py      # Psychologist profile/permissions (685 lines) — ACTIVE
│   │   │   ├── appointments.py       # Appointment CRUD (121 lines) — ACTIVE
│   │   │   ├── auth_public.py        # WhatsApp OTP auth (523 lines) — ACTIVE
│   │   │   ├── whatsapp.py           # WhatsApp message endpoints (752 lines) — ACTIVE
│   │   │   ├── chat.py               # AI chat (634 lines) — ACTIVE
│   │   │   ├── chat/                 # Chat sub-routers (main + onboarding)
│   │   │   ├── finance.py            # Monolithic finance (2,065 lines) — ACTIVE (being modularized)
│   │   │   ├── finance/              # Finance sub-routers (records, recurring, accountant, mock)
│   │   │   ├── admin.py              # Legacy monolithic admin (191 lines) — ACTIVE (WhatsApp auth-instance)
│   │   │   ├── admin/                # 13 admin sub-routers (most DORMANT)
│   │   │   ├── billing.py            # Subscription billing (79 lines) — ACTIVE
│   │   │   ├── asaas_webhooks.py      # ASAAS payment webhooks (44 lines) — ACTIVE
│   │   │   ├── invitations.py        # Patient invitations (361 lines) — ACTIVE (dormant in main.py)
│   │   │   ├── ai.py                 # AI endpoints (211 lines) — DORMANT
│   │   │   ├── clinical_ai.py        # Clinical AI (97 lines) — DORMANT
│   │   │   ├── supervision.py        # Supervision (1,214 lines) — DORMANT
│   │   │   ├── feedback.py           # Feedback (180 lines) — DORMANT
│   │   │   ├── usage.py              # Usage tracking (197 lines) — DORMANT
│   │   │   ├── accountants_public.py # (103 lines) — DORMANT
│   │   │   ├── webhooks.py           # (135 lines) — DORMANT
│   │   │   ├── attendance.py         # (156 lines) — DORMANT
│   │   │   └── patient.py            # (232 lines) — DORMANT
│   │   ├── services/                 # Business logic layer (38 files)
│   │   │   ├── auth.py               # JWT verification, role resolution (16.5KB)
│   │   │   ├── supabase.py           # Supabase client singleton (service_role key)
│   │   │   ├── whatsapp_service.py   # Evolution API HTTP client (11.4KB)
│   │   │   ├── whatsapp_dispatcher.py# Outbox processing, retry queue (17.9KB)
│   │   │   ├── asaas.py              # ASAAS payment gateway (8.0KB)
│   │   │   ├── feature_access.py     # Feature grants resolution
│   │   │   ├── approval_manager.py   # Human-in-the-loop approvals
│   │   │   ├── avatar_resolver.py    # Avatar URL resolution (5.1KB)
│   │   │   ├── health_check.py       # Evolution API health check
│   │   │   ├── rate_limiter.py       # Rate limiting
│   │   │   ├── placeholder_engine.py # Message template substitution
│   │   │   ├── agent_action_executor.py
│   │   │   ├── agent_manager.py
│   │   │   ├── agno_knowledge.py     # Knowledge base (9.0KB)
│   │   │   ├── clinical_ai.py        # AI-assisted notes (15.8KB)
│   │   │   ├── usage_tracker.py      # Usage metrics (16.4KB)
│   │   │   ├── mock_payments.py      # Payment simulation (13KB)
│   │   │   ├── firebase.py           # Legacy compat shim (220B)
│   │   │   └── ... (20+ more files)
│   │   ├── models/                   # Pydantic domain models (12 files)
│   │   │   ├── __init__.py           # Re-exports with deprecation warning for schemas.py
│   │   │   ├── base.py               # BaseIDModel, UIPreferences, AIUIPermissions
│   │   │   ├── psychologist.py
│   │   │   ├── patient.py
│   │   │   ├── appointments.py
│   │   │   ├── finance.py
│   │   │   ├── clinical.py
│   │   │   ├── ai.py
│   │   │   ├── supervision.py
│   │   │   └── schemas.py            # Legacy monolithic (34.7KB, DEPRECATED)
│   │   └── agents/                   # AI agent subsystem (Agno)
│   │       ├── secretary.py          # Main secretary agent (21KB)
│   │       ├── orchestrator.py       # Agent orchestration
│   │       ├── base_orchestrator.py  # Async delegation base
│   │       ├── agno_tools.py         # Agno tool definitions (9.7KB)
│   │       ├── hooks.py              # Lifecycle hooks
│   │       ├── prompts.py
│   │       ├── tool_schemas.py
│   │       ├── models.py
│   │       ├── specialized/          # 4 domain agents
│   │       └── tools/                # 9 tool modules
│   ├── pyproject.toml                # Poetry config
│   ├── .env                          # Environment variables (never committed)
│   └── .gitignore
├── frontend/                  # Vue 3 SPA with TypeScript + PWA
│   ├── src/
│   │   ├── main.ts                   # Vue app bootstrap
│   │   ├── App.vue                   # Root component
│   │   ├── style.css                 # Global styles (Tailwind)
│   │   ├── sw.ts                     # Service Worker (PWA)
│   │   ├── router/
│   │   │   └── index.ts              # Route definitions + auth guard (beforeEach)
│   │   ├── views/                    # 40 page-level Vue components
│   │   │   ├── Agenda.vue            # ACTIVE
│   │   │   ├── Patients.vue          # ACTIVE
│   │   │   ├── PatientDetails.vue    # ACTIVE
│   │   │   ├── Finance.vue           # ACTIVE
│   │   │   ├── Records.vue           # ACTIVE
│   │   │   ├── Settings.vue          # ACTIVE
│   │   │   ├── Login.vue             # ACTIVE
│   │   │   ├── LandingPage.vue       # ACTIVE
│   │   │   ├── AdminIntegrations.vue # ACTIVE
│   │   │   ├── AdminWebhookLog.vue   # ACTIVE
│   │   │   ├── Admin*.vue (11 files) # DORMANT
│   │   │   ├── Patient*.vue (5 files)# DORMANT
│   │   │   ├── SupervisionHub.vue    # DORMANT
│   │   │   ├── Dashboard.vue         # DORMANT
│   │   │   └── ... (20+ more)         # DORMANT
│   │   ├── components/               # 11 domain directories
│   │   │   ├── ui/                   # 20+ low-level primitives (Reka UI based)
│   │   │   ├── layout/               # Navbar, PerspectiveSwitcher
│   │   │   ├── agenda/               # Calendar, AppointmentForm, AvailabilityManager
│   │   │   ├── assistant/            # ChatWidget, orb/, visuals/
│   │   │   ├── auth/                 # LogoutOverlay
│   │   │   ├── finance/              # BillingSummary, PaymentHistory, dashboards
│   │   │   ├── integrations/         # WhatsappSettings
│   │   │   ├── patient/              # PatientChat
│   │   │   ├── settings/             # MessageTemplateEditor, WhatsAppNotificationToggles
│   │   │   ├── onboarding/           # BioAIGenerator
│   │   │   └── supervision/          # RequestsBoard, SupervisorCatalog
│   │   ├── composables/              # 18 Vue composables
│   │   │   ├── useAuth.ts            # Auth state + supabase.auth methods
│   │   │   ├── usePerspective.ts     # Role-based perspective management
│   │   │   ├── useUIPreferences.ts   # UI density, sidebar, perspective pref
│   │   │   ├── useAppointments.ts
│   │   │   ├── useChat.ts
│   │   │   ├── useFinance.ts
│   │   │   ├── useAssistant.ts
│   │   │   ├── useFeatureAccess.ts
│   │   │   └── ... (10 more)
│   │   ├── services/                 # Integration layer
│   │   │   ├── api.ts                # HTTP client (fetch-based, auto Bearer)
│   │   │   ├── supabase.ts           # Supabase JS client (single instance)
│   │   │   ├── clientStorage.ts      # sessionStorage + localStorage abstraction
│   │   │   ├── whatsapp.ts           # WhatsApp-specific API calls
│   │   │   ├── firebase.ts           # Firebase legacy compat
│   │   │   └── pwaUpdate.ts          # PWA update notification
│   │   ├── config/
│   │   │   └── perspectiveAccess.ts  # Route-per-role whitelist
│   │   ├── lib/                      # Utility modules
│   │   │   ├── utils.ts
│   │   │   └── avatar.ts
│   │   └── docs/                     # In-app documentation (markdown)
│   ├── public/                       # PWA icons, favicon
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts                # Vite + Vue + Tailwind + PWA
│   └── tsconfig.json / tsconfig.app.json / tsconfig.node.json
├── supabase/                  # Supabase local development
│   ├── config.toml                   # API, DB, schema config (public + graphql_public)
│   └── migrations/                   # 26 SQL migration files (00001-00026)
├── .planning/                 # GSD workflow artifacts
│   ├── ROADMAP.md
│   ├── STATE.md
│   ├── codebase/                     # This directory
│   ├── intel/                        # Architecture documents
│   ├── notes/
│   ├── todos/
│   └── seeds/
├── docker/
│   └── evolution/                    # Evolution API WhatsApp service (Docker)
├── firebase.json                     # Firebase Hosting config (frontend deploy)
├── package.json                      # Root scripts
└── *.sh                              # Deployment scripts
```

## Directory Purposes

**`backend/app/api/`:**
- Purpose: HTTP route handlers organized by domain
- Contains: FastAPI APIRouter modules for each domain (25 modules total)
- Key files: `finance.py` (2,065 lines, monolithic, being modularized), `auth_public.py` (WhatsApp OTP), `admin/__init__.py` (dynamic import of legacy admin.py)
- Package sub-routers: `admin/` (13 files), `finance/` (5 files), `chat/` (3 files)

**`backend/app/services/`:**
- Purpose: Business logic layer — domain operations, external integrations, auth
- Contains: 38 service modules
- Key files: `auth.py` (16.5KB, JWT verification + RBAC), `supabase.py` (DB singleton), `whatsapp_service.py` (11.4KB, Evolution API), `whatsapp_dispatcher.py` (17.9KB, outbox queue), `asaas.py` (8.0KB, payment gateway)

**`backend/app/models/`:**
- Purpose: Type-safe data contracts with Pydantic validation
- Contains: 8 domain model modules + 1 legacy monolith
- Key files: `base.py` (base model with auto ID/timestamps), `schemas.py` (34.7KB legacy, deprecated)

**`backend/app/agents/`:**
- Purpose: AI multi-agent subsystem using Agno framework
- Contains: Secretary agent, orchestrator, 4 specialized agents, 9 tool modules
- Key files: `secretary.py` (21KB, main agent), `tools/scheduler.py` (10KB), `tools/patients.py` (6.5KB)

**`frontend/src/views/`:**
- Purpose: Page-level Vue components, each corresponding to a route
- Contains: 40 view components (11 active, 29 dormant)

**`frontend/src/components/`:**
- Purpose: Reusable Vue components organized by feature domain
- Contains: 11 domain directories + `ui/` directory with 20+ low-level UI primitives

**`frontend/src/composables/`:**
- Purpose: Vue 3 Composition API reusable stateful logic
- Contains: 18 composables for auth, perspective, appointments, finance, chat, etc.

**`frontend/src/services/`:**
- Purpose: Frontend integration services
- Contains: HTTP API client, Supabase JS client, client storage, PWA update, WhatsApp

**`supabase/`:**
- Purpose: Supabase local development configuration
- Contains: 26 SQL migrations, config.toml, seed data

## Key File Locations

**Entry Points:**
- `backend/app/main.py`: FastAPI application bootstrap, middleware, router mounting, scheduler
- `frontend/index.html`: HTML entry point loading `src/main.ts`
- `frontend/src/main.ts`: Vue 3 app creation and mounting

**Configuration:**
- `backend/pyproject.toml`: Python dependencies (Poetry)
- `frontend/package.json`: Node dependencies (pnpm)
- `frontend/vite.config.ts`: Vite build config with Vue, Tailwind, PWA, manual chunks
- `frontend/tsconfig.json`: TypeScript config with `@/` path alias
- `supabase/config.toml`: Supabase local development config
- `firebase.json`: Firebase Hosting config (frontend deployment)

**Core Logic (Backend):**
- `backend/app/services/auth.py`: JWT verification, role resolution, tenant scoping
- `backend/app/services/supabase.py`: Database client singleton
- `backend/app/services/whatsapp_dispatcher.py`: Message queue processing
- `backend/app/services/asaas.py`: Payment gateway integration
- `backend/app/services/feature_access.py`: Feature grants with plan fallback
- `backend/app/services/approval_manager.py`: Human-in-the-loop approvals
- `backend/app/api/auth_public.py`: WhatsApp OTP authentication endpoints

**Core Logic (Frontend):**
- `frontend/src/services/api.ts`: Backend HTTP client (fetch-based, auto Bearer token)
- `frontend/src/services/supabase.ts`: Supabase Auth client
- `frontend/src/router/index.ts`: Route definitions and navigation guard
- `frontend/src/composables/useAuth.ts`: Auth state management
- `frontend/src/composables/usePerspective.ts`: Role-based perspective management
- `frontend/src/config/perspectiveAccess.ts`: Route-per-role whitelist

**Testing:**
- No test files detected in current codebase (test infrastructure removed during Supabase migration)

## Naming Conventions

**Files:**
- Python: `snake_case.py` throughout backend (e.g., `agent_action_executor.py`, `whatsapp_dispatcher.py`)
- TypeScript: `camelCase.ts` (e.g., `clientStorage.ts`, `perspectiveAccess.ts`, `designSystemScanner.ts`)
- Vue: `PascalCase.vue` (e.g., `ChatWidget.vue`, `AIAuthorizationModal.vue`, `AvailabilityManager.vue`)
- Documentation: `UPPERCASE.md` (e.g., `ARCHITECTURE.md`, `STACK.md`)

**Directories:**
- Backend: `snake_case/` (e.g., `app/agents/specialized/`, `app/agents/tools/`)
- Frontend: `kebab-case/` for component groups (e.g., `assistant/orb/`, `assistant/visuals/`, `layout/`, `ui/`)

## Where to Add New Code

**New API Endpoint:**
- Primary code: Add route handler in existing `backend/app/api/<domain>.py` or new file in domain sub-directory
- Register router: Add `app.include_router()` call in `backend/app/main.py`
- Route prefix: Defined on the `APIRouter(prefix="/<domain>")` instance

**New Service / Business Logic:**
- Implementation: `backend/app/services/<service_name>.py`
- No central registration needed — services are imported directly by route handlers

**New Model / Schema:**
- Implementation: `backend/app/models/<domain>.py`
- Per existing pattern, create domain-specific module then add to `__all__` in `__init__.py`

**New Agent or Tool:**
- Specialized agent: `backend/app/agents/specialized/<agent_name>.py`
- Agent tool: `backend/app/agents/tools/<tool_name>.py`

**New Frontend View:**
- Implementation: `frontend/src/views/<ViewName>.vue` (PascalCase)
- Route registration: Add entry in `frontend/src/router/index.ts` (lazy import with `() => import()`)
- For dormant routes that are being reactivated: Uncomment existing commented-out route definition

**New Frontend Component:**
- Domain-specific: `frontend/src/components/<domain>/<ComponentName>.vue` (PascalCase)
- UI primitive: `frontend/src/components/ui/<component-name>.vue` (kebab-case)

**New Composable:**
- Implementation: `frontend/src/composables/use<Feature>.ts` (camelCase)

**Database Migration:**
- Add new migration: `supabase/migrations/<sequence>_<description>.sql`
- Apply via `supabase db push` or `supabase migration up`

---

*Structure analysis: 2026-06-01*
