# Codebase Structure

**Analysis Date:** 2026-05-19

## Directory Layout

```
PsicoSecretary-/
├── backend/               # Python FastAPI backend (Agno-powered AI + Firebase)
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                   # FastAPI app entry point
│   │   ├── models/                   # Pydantic domain models
│   │   │   ├── __init__.py
│   │   │   ├── base.py               # BaseIDModel, shared types
│   │   │   ├── schemas.py            # Legacy/deprecated single-file schemas
│   │   │   ├── psychologist.py
│   │   │   ├── patient.py
│   │   │   ├── appointments.py
│   │   │   ├── clinical.py
│   │   │   ├── finance.py
│   │   │   ├── ai.py
│   │   │   ├── supervision.py
│   │   │   └── REFACTORING_GUIDE.md
│   │   ├── api/                      # Route handlers (APIRouter modules)
│   │   │   ├── __init__.py           # Central router re-export
│   │   │   ├── admin.py              # Legacy monolithic admin routes (137KB)
│   │   │   ├── admin/                # Domain-split admin sub-routers
│   │   │   │   ├── __init__.py
│   │   │   │   ├── _shared.py
│   │   │   │   ├── accountants.py
│   │   │   │   ├── agentos.py
│   │   │   │   ├── ai_pricing.py
│   │   │   │   ├── billing.py
│   │   │   │   ├── branding.py
│   │   │   │   ├── invitations.py
│   │   │   │   ├── overview.py
│   │   │   │   ├── patients.py
│   │   │   │   ├── prompts.py
│   │   │   │   ├── usage.py
│   │   │   │   └── whatsapp.py
│   │   │   ├── accountants_public.py
│   │   │   ├── ai.py
│   │   │   ├── appointments.py
│   │   │   ├── auth_public.py
│   │   │   ├── chat.py
│   │   │   ├── chat/                 # Chat sub-routers
│   │   │   ├── clinical_ai.py
│   │   │   ├── feedback.py
│   │   │   ├── finance.py            # Legacy monolithic finance routes (75KB)
│   │   │   ├── finance/              # Domain-split finance sub-routers
│   │   │   ├── invitations.py
│   │   │   ├── patient.py
│   │   │   ├── patients.py
│   │   │   ├── psychologists.py      # (26KB)
│   │   │   ├── supervision.py        # (44KB)
│   │   │   ├── usage.py
│   │   │   ├── webhooks.py
│   │   │   └── whatsapp.py
│   │   ├── services/                 # Business logic + external integrations
│   │   │   ├── __init__.py           # Service re-exports, singleton instances
│   │   │   ├── agent_action_executor.py
│   │   │   ├── agent_manager.py
│   │   │   ├── agentos.py
│   │   │   ├── agno_knowledge.py
│   │   │   ├── ai_execution.py       # AI execution with deadline/retry
│   │   │   ├── ai_model_factory.py   # Model creation factory
│   │   │   ├── alert_service.py
│   │   │   ├── approval_manager.py   # Human loop for sensitive AI actions
│   │   │   ├── auth.py               # Firebase token verification + RBAC
│   │   │   ├── avatar_resolver.py
│   │   │   ├── billing_catalog.py
│   │   │   ├── bio_generator.py
│   │   │   ├── calendar_links.py
│   │   │   ├── clinical_ai.py
│   │   │   ├── context_cache.py
│   │   │   ├── email_service.py
│   │   │   ├── evolution_ai.py
│   │   │   ├── feature_access.py
│   │   │   ├── firebase.py           # FirebaseService CRUD wrapper
│   │   │   ├── health_check.py
│   │   │   ├── mock_payments.py
│   │   │   ├── model_router.py
│   │   │   ├── orb_branding.py
│   │   │   ├── parallel_tool_executor.py
│   │   │   ├── pre_consultation_pipeline.py
│   │   │   ├── prompt_registry.py
│   │   │   ├── rate_limiter.py
│   │   │   ├── supervision_privacy_guard.py
│   │   │   ├── supervision_profile_prefill.py
│   │   │   ├── usage_tracker.py
│   │   │   ├── webpush_service.py
│   │   │   ├── whatsapp_dispatcher.py
│   │   │   ├── whatsapp_errors.py
│   │   │   ├── whatsapp_instance.py
│   │   │   ├── whatsapp_qr.py
│   │   │   └── whatsapp_service.py
│   │   ├── agents/                   # AI Agent subsystem
│   │   │   ├── __init__.py
│   │   │   ├── base_orchestrator.py  # Async delegation base class
│   │   │   ├── hooks.py
│   │   │   ├── models.py             # Agent delegation result types
│   │   │   ├── orchestrator.py       # SecretaryOrchestrator (Agno Team)
│   │   │   ├── prompts.py
│   │   │   ├── secretary.py
│   │   │   ├── agno_tools.py
│   │   │   ├── tool_schemas.py
│   │   │   ├── specialized/          # Domain-specific agents
│   │   │   │   ├── __init__.py
│   │   │   │   ├── clinical.py
│   │   │   │   ├── finance.py
│   │   │   │   ├── patient_care.py
│   │   │   │   └── scheduling.py
│   │   │   └── tools/                # Agent tool implementations
│   │   │       ├── action_helpers.py
│   │   │       ├── bridge.py
│   │   │       ├── financial.py
│   │   │       ├── invitations.py
│   │   │       ├── knowledge.py
│   │   │       ├── memory.py
│   │   │       ├── patients.py
│   │   │       ├── scheduler.py
│   │   │       └── whatsapp.py
│   │   └── errors/                   # Custom error modules
│   ├── requirements.txt
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── Procfile
│   ├── .env.example
│   ├── deploy-backend.sh
│   └── AGNO_FEATURES_COMPLETE.md
├── frontend/                # Vue 3 SPA with TypeScript + PWA
│   ├── src/
│   │   ├── main.ts                   # Vue app bootstrap
│   │   ├── App.vue                   # Root component with app shell
│   │   ├── style.css                 # Global styles (Tailwind)
│   │   ├── pwa-env.d.ts
│   │   ├── sw.ts                     # Service Worker
│   │   ├── router/
│   │   │   └── index.ts              # Vue Router configuration + guards
│   │   ├── views/                    # Page-level components (37 views)
│   │   │   ├── Dashboard.vue
│   │   │   ├── Patients.vue
│   │   │   ├── PatientDetails.vue
│   │   │   ├── Finance.vue
│   │   │   ├── Records.vue
│   │   │   ├── Settings.vue
│   │   │   ├── SupervisionHub.vue
│   │   │   ├── Admin*.vue
│   │   │   ├── Patient*.vue          # Patient-facing views
│   │   │   ├── Login.vue
│   │   │   ├── LandingPage.vue
│   │   │   └── ...
│   │   ├── components/               # Reusable components by domain
│   │   │   ├── agenda/               # AvailabilityManager, TimelineWidget
│   │   │   ├── assistant/            # ChatWidget, AIAuthorizationModal, orb/
│   │   │   ├── auth/                 # LogoutOverlay
│   │   │   ├── finance/              # OwnerFinanceDashboard, PatientFinanceDashboard
│   │   │   ├── integrations/         # WhatsappSettings
│   │   │   ├── layout/               # Navbar, PerspectiveSwitcher
│   │   │   ├── onboarding/           # BioAIGenerator
│   │   │   ├── supervision/          # RequestsBoard, SupervisionProfileForm, SupervisorCatalog
│   │   │   └── ui/                   # Low-level UI primitives (shadcn-like)
│   │   │       ├── button/           # <Button> component
│   │   │       ├── card/
│   │   │       ├── dialog/
│   │   │       ├── input/
│   │   │       ├── sheet/
│   │   │       └── ...               # 20+ UI primitive directories
│   │   ├── composables/              # Vue 3 composables (shared reactive logic)
│   │   │   ├── useAuth.ts
│   │   │   ├── useAssistant.ts
│   │   │   ├── usePerspective.ts
│   │   │   ├── useUIPreferences.ts
│   │   │   ├── useAIDispatcher.ts
│   │   │   ├── useFeatureAccess.ts
│   │   │   └── ...                   # 13 composables total
│   │   ├── services/                 # Service integrations
│   │   │   ├── api.ts                # Backend HTTP client
│   │   │   ├── firebase.ts           # Firebase Auth initialization
│   │   │   ├── clientStorage.ts      # Session/local storage helpers
│   │   │   ├── pwaUpdate.ts          # PWA update manager
│   │   │   ├── whatsapp.ts           # WhatsApp QR code display
│   │   │   └── designSystemScanner.ts
│   │   ├── config/
│   │   │   └── perspectiveAccess.ts  # Role-based route access rules
│   │   ├── lib/
│   │   │   ├── utils.ts
│   │   │   └── avatar.ts
│   │   ├── docs/                     # In-app documentation (markdown)
│   │   │   ├── agenda.md, ai-assistant.md, ai-secretary.md, finance.md, etc.
│   │   │   └── docs-config.ts
│   │   └── assets/                   # Static images
│   ├── public/                       # PWA icons, favicon
│   ├── index.html                    # HTML entry point
│   ├── package.json
│   ├── vite.config.ts
│   ├── vitest.config.ts
│   ├── tsconfig.json / tsconfig.app.json / tsconfig.node.json
│   └── components.json               # shadcn-vue / Reka UI config
├── docs/                      # Project documentation
│   ├── ARCHITECTURE.md
│   ├── API.openapi.yaml
│   ├── AI_AGENT_ENGINE.md
│   ├── AI_SPEC.md
│   ├── BRD.md
│   ├── DATA_FLOW.md
│   ├── DATA_MODEL.md
│   ├── SECURITY_LGPD.md
│   ├── SRS.md
│   ├── ROADMAP.md
│   └── ... (18 doc files)
├── docker/
│   └── evolution/
├── design-system/             # Design system definition
├── .agent/                    # Agent working directory
├── .planning/                 # GSD planning artifacts
│   ├── codebase/              # Codebase analysis documents
│   ├── ROADMAP.md
│   └── notes/ seeds/ research/ todos/
├── docker-compose.local.yml
├── firebase.json
├── firestore.rules
├── package.json               # Root monorepo scripts
└── *.sh                       # Deployment scripts
```

## Directory Purposes

**`backend/app/api/`:**
- Purpose: HTTP route handlers organized by domain
- Contains: FastAPI APIRouter modules for each domain (patients, finance, chat, admin, supervision, etc.)
- Key files: `admin.py` (137KB monolithic), `finance.py` (75KB monolithic), `supervision.py` (44KB), `psychologists.py` (26KB), `admin/_shared.py` (shared helpers)

**`backend/app/services/`:**
- Purpose: Business logic layer - all domain operations, external integrations, AI execution
- Contains: Singleton service classes and utility functions (39 files)
- Key files: `firebase.py` (Firestore CRUD wrapper), `auth.py` (Firebase JWT verification), `whatsapp_service.py`, `ai_execution.py`, `approval_manager.py`, `prompt_registry.py` (49KB), `pre_consultation_pipeline.py` (31KB)

**`backend/app/models/`:**
- Purpose: Type-safe data contracts with Pydantic validation
- Contains: Domain-organized Pydantic models (12 files)
- Key files: `base.py` (base model with auto ID/timestamps), `__init__.py` (central re-export with deprecation warning for legacy imports)

**`backend/app/agents/`:**
- Purpose: AI multi-agent orchestration subsystem
- Contains: Orchestrator, specialized agents, tools, prompts, model definitions
- Key files: `orchestrator.py` (main orchestrator using Agno Teams), `base_orchestrator.py` (async delegation framework), `specialized/*.py` (4 domain agents), `tools/*.py` (9 tool modules)

**`frontend/src/views/`:**
- Purpose: Page-level Vue components, each corresponding to a route
- Contains: 37 view components including admin (12), patient (4), and main app views

**`frontend/src/components/`:**
- Purpose: Reusable Vue components organized by feature domain
- Contains: 9 domain directories + `ui/` directory with 20+ low-level UI primitives (button, card, dialog, input, sheet, etc.)

**`frontend/src/composables/`:**
- Purpose: Vue 3 Composition API reusable stateful logic
- Contains: 13 composables for auth, assistant, perspective, UI preferences, feature access, etc.

**`frontend/src/services/`:**
- Purpose: Frontend integration services
- Contains: API HTTP client, Firebase auth client, client storage, PWA update manager, WhatsApp integration

**`docs/`:**
- Purpose: Project-level documentation
- Contains: Architecture docs, API spec, SRS/BRD, data flow/model docs, security docs, test plans

## Key File Locations

**Entry Points:**
- `backend/app/main.py`: FastAPI application bootstrap, middleware, router mounting, scheduler
- `frontend/index.html`: HTML entry point loading `src/main.ts`
- `frontend/src/main.ts`: Vue 3 app creation and mounting

**Configuration:**
- `package.json` (root): Monorepo scripts for dev, deploy, clean
- `backend/pyproject.toml`: Python dependencies (Poetry)
- `backend/requirements.txt`: Python dependencies (pip freeze)
- `backend/Dockerfile`: Container definition for Cloud Run
- `frontend/package.json`: Node dependencies (pnpm)
- `frontend/vite.config.ts`: Vite build config with PWA, Tailwind, aliases
- `frontend/tsconfig.json / tsconfig.app.json / tsconfig.node.json`: TypeScript config
- `frontend/vitest.config.ts`: Test configuration
- `firebase.json`: Firebase project config (hosting, functions, emulators)
- `firestore.rules`: Firestore security rules
- `docker-compose.local.yml`: Local dev Docker Compose

**Core Logic (Backend):**
- `backend/app/services/firebase.py`: Firestore database abstraction
- `backend/app/services/auth.py`: Authentication and authorization
- `backend/app/services/ai_execution.py`: AI model execution with deadlines
- `backend/app/agents/orchestrator.py`: Main AI orchestrator
- `backend/app/services/whatsapp_dispatcher.py`: WhatsApp message queue processing
- `backend/app/services/usage_tracker.py`: AI usage tracking and billing

**Core Logic (Frontend):**
- `frontend/src/services/api.ts`: Backend API client
- `frontend/src/services/firebase.ts`: Firebase Auth client
- `frontend/src/router/index.ts`: Route definitions and navigation guards
- `frontend/src/composables/useAuth.ts`: Auth state management
- `frontend/src/composables/useAssistant.ts`: AI assistant interaction

**Testing:**
- `backend/.coveragerc`: Coverage configuration
- `frontend/vitest.config.ts`: Vitest config
- `frontend/src/tests/Login.spec.ts`: Login test
- `frontend/src/tests/router.spec.ts`: Router test

## Naming Conventions

**Files:**
- Python: `snake_case.py` throughout backend (e.g., `agent_action_executor.py`, `pre_consultation_pipeline.py`)
- TypeScript: `camelCase.ts` (e.g., `clientStorage.ts`, `pwaUpdate.ts`, `designSystemScanner.ts`)
- Vue: `PascalCase.vue` (e.g., `ChatWidget.vue`, `AIAuthorizationModal.vue`, `AvailabilityManager.vue`)
- Documentation: `UPPERCASE.md` (e.g., `ARCHITECTURE.md`, `DATA_FLOW.md`, `DEPLOYMENT_GUIDE.md`)

**Directories:**
- Backend: `snake_case/` (e.g., `app/agents/specialized/`, `app/agents/tools/`, `app/api/admin/`)
- Frontend: `kebab-case/` for component groups (e.g., `assistant/orb/`, `assistant/visuals/`, `layout/`, `ui/`)
- Config/environment: `dot.case/` (e.g., `.agent/`, `.planning/`, `.playwright-cli/`)

**Functions:**
- Python: `snake_case()` for functions, `PascalCase()` for class constructors
- TypeScript/Vue: `camelCase()` for functions, `PascalCase` for component names in imports

**Variables:**
- Python: `snake_case`
- TypeScript: `camelCase`
- Environment variables: `UPPER_SNAKE_CASE` with prefix (e.g., `VITE_API_URL`, `FIREBASE_SERVICE_ACCOUNT_PATH`, `MOCK_AUTH`)

**Types:**
- Python: `PascalCase` for Pydantic models (e.g., `Appointment`, `PatientCreate`, `EvolutionNote`)
- TypeScript: `PascalCase` for types and interfaces (e.g., `Perspective`)

## Where to Add New Code

**New API Endpoint:**
- Primary code: Create route handler in existing `backend/app/api/<domain>.py` or add new file in domain sub-directory
- Register router: Add `include_router()` call in `backend/app/main.py`
- Export via: Add to `backend/app/api/__init__.py` if creating new module

**New Service / Business Logic:**
- Implementation: `backend/app/services/<service_name>.py`
- Export: Add import and `__all__` entry to `backend/app/services/__init__.py`

**New Model / Schema:**
- Implementation: `backend/app/models/<domain>.py`
- Export: Add import and `__all__` entry to `backend/app/models/__init__.py`

**New Agent or Tool:**
- Specialized agent: `backend/app/agents/specialized/<agent_name>.py` + export in `__init__.py`
- Agent tool: `backend/app/agents/tools/<tool_name>.py`

**New Frontend View:**
- Implementation: `frontend/src/views/<ViewName>.vue`
- Route registration: Add route entry in `frontend/src/router/index.ts`

**New Frontend Component:**
- Domain-specific: `frontend/src/components/<domain>/<ComponentName>.vue`
- UI primitive: `frontend/src/components/ui/<component-name>/` (if multi-file) or `frontend/src/components/ui/<component-name>.vue` (if single-file)

**New Composable:**
- Implementation: `frontend/src/composables/use<Feature>.ts`

**Tests:**
- Frontend: `frontend/src/tests/<test_name>.spec.ts`

## Special Directories

**`.planning/`:**
- Purpose: GSD workflow artifacts (roadmap, codebase analysis, notes, seeds, todos)
- Generated: Yes (by GSD tools)
- Committed: Yes

**`.agent/`:**
- Purpose: Agent working directory for GSD autonomous mode
- Generated: Yes
- Committed: Yes

**`docker/evolution/`:**
- Purpose: Evolution API WhatsApp service Docker configuration
- Generated: No
- Committed: Yes

**`frontend/public/`:**
- Purpose: Static assets served as-is (PWA icons, favicon)
- Generated: No
- Committed: Yes

**`frontend/src/assets/`:**
- Purpose: Imported static assets (images, SVG)
- Generated: No
- Committed: Yes

**`frontend/src/docs/`:**
- Purpose: In-app documentation displayed within the frontend
- Generated: No
- Committed: Yes

---

*Structure analysis: 2026-05-19*
