# Technology Stack

**Analysis Date:** 2026-05-19

## Languages

**Primary:**
- Python 3.10+ - Backend API (`backend/`)
- TypeScript 5.9 - Frontend application (`frontend/src/`)

**Secondary:**
- HTML/CSS - Frontend views and component styling
- SQL - Firestore rules and Evolution API PostgreSQL (indirect)

## Runtime

**Environment:**
- Backend: Python 3.12 (Docker image `python:3.12-slim` in `backend/Dockerfile`)
- Frontend: Node.js target via Vite dev server

**Package Manager:**
- Backend: Poetry 0.x (defined in `backend/pyproject.toml`), with `requirements.txt` pinned for Docker builds
- Frontend: pnpm (frontend build), lockfile at `pnpm-lock.yaml`
- Root: npm/pnpm with `concurrently` for orchestration scripts
- Lockfiles: `pnpm-lock.yaml` (frontend), `backend/poetry.lock` (backend)

## Frameworks

**Core:**
- FastAPI 0.128.0 - Backend web framework (`backend/app/main.py`)
- Uvicorn 0.40.0 - ASGI server (`backend/Dockerfile`, `backend/requirements.txt`)
- Vue 3.5.24 - Frontend SPA framework (`frontend/package.json`)
- Vite 7.2.4 - Frontend build tool and dev server (`frontend/vite.config.ts`)

**AI/Agent:**
- Agno 2.4.7 - Multi-agent orchestration framework (`backend/app/agents/orchestrator.py`)
- OpenAI SDK 2.16.0 - LLM API client (`backend/requirements.txt`)
- DeepSeek API - Secondary LLM provider (configured via env vars in `backend/.env.example`)

**Testing:**
- Pytest 8.x - Backend unit/integration tests (`backend/pytest.ini`)
- Pytest-asyncio 0.23 - Async test support (`backend/pyproject.toml`)
- Pytest-cov 5.0 - Coverage reporting (`backend/.coveragerc`)
- Vitest - Frontend test runner (`frontend/vitest.config.ts`)
- Playwright CLI - E2E browser testing (`.playwright-cli/` directory present)

**Build/Dev:**
- Poetry - Backend dependency management (`backend/pyproject.toml`)
- pnpm - Frontend package management
- Concurrently 9.1.2 - Root dev script orchestration (`package.json`)
- Firebase Emulators - Local development Firebase simulation

## Key Dependencies

**Critical Backend:**
- `fastapi==0.128.0` - Core web framework
- `uvicorn==0.40.0` - ASGI server
- `agno==2.4.7` - AI agent orchestration framework
- `firebase_admin==7.1.0` - Firebase backend integration (auth, Firestore, storage)
- `google-cloud-firestore==2.23.0` - Firestore database client
- `google-cloud-storage==3.8.0` - Cloud Storage client
- `openai==2.16.0` - LLM API client
- `pydantic==2.12.5` - Data validation/schemas
- `APScheduler==3.10.4` - Background job scheduling
- `PyJWT==2.11.0` - JWT token handling
- `httpx==0.28.1` - Async HTTP client
- `pywebpush==2.1.0` - Web Push notifications (VAPID)
- `python-multipart==0.0.22` - Form data parsing
- `python-dotenv==1.2.1` - Environment variable loading

**Critical Frontend:**
- `vue@3.5.24` - SPA framework
- `vue-router@4.6.4` - Client-side routing
- `firebase@12.8.0` - Firebase client SDK (auth + Firestore)
- `reka-ui@2.8.0` - Headless UI component primitives
- `tailwindcss@4.1.18` - Utility-first CSS framework
- `@tailwindcss/vite@4.1.18` - Tailwind Vite plugin
- `lucide-vue-next@0.563.0` - Icon library
- `@vueuse/core@14.1.0` - Composition API utilities
- `vue-sonner@2.0.9` - Toast notifications
- `class-variance-authority@0.7.1` + `clsx@2.1.1` + `tailwind-merge@3.4.0` - Component styling utilities
- `vite-plugin-pwa@1.2.0` - PWA support
- `markdown-it@14.1.0` - Markdown rendering
- `@internationalized/date@3.10.1` - Date handling
- `typescript@5.9.3` - Type checking
- `tw-animate-css@1.4.0` - Animation utilities

**Infrastructure:**
- `google-auth==2.48.0` - Google Cloud auth
- `google-api-core==2.29.0` - Google Cloud core library
- `grpcio==1.76.0` - gRPC (Firestore transport)

## Configuration

**Environment:**
- Backend: `.env` file loaded via `python-dotenv` at startup (`backend/app/main.py`, line 13)
- Frontend: `.env` / `.env.production` files read by Vite (`VITE_*` prefix)
- Emulator mode: triggered when `VITE_FIREBASE_PROJECT_ID` starts with `demo-`
- Mock auth: enabled via `MOCK_AUTH=1` env var

**Key configs required (backend):**
- `OPENAI_API_KEY` - Primary AI provider
- `FIREBASE_SERVICE_ACCOUNT_PATH` - Firebase admin credentials
- `EVOLUTION_API_URL` / `EVOLUTION_API_KEY` - WhatsApp API
- `AI_FAST_MODEL_ID`, `AI_COMPLEX_MODEL_ID`, `AI_DEFAULT_MODEL_ID` - Model selection
- `WEBPUSH_VAPID_PUBLIC_KEY` / `WEBPUSH_VAPID_PRIVATE_KEY` - Push notifications

**Key configs required (frontend):**
- `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`, `VITE_FIREBASE_PROJECT_ID`, etc. - Firebase project
- `VITE_API_URL` - Backend API endpoint

**Build:**
- `backend/Dockerfile` - Docker image for Cloud Run
- `frontend/vite.config.ts` - Vite + Vue + Tailwind + PWA plugins
- `frontend/tsconfig.json` + `tsconfig.app.json` + `tsconfig.node.json` - TypeScript config with `@/` path alias
- `frontend/vitest.config.ts` - Test runner with jsdom environment
- `root/package.json` - Root orchestration scripts

**Infrastructure:**
- `firebase.json` - Firebase Hosting + Firestore rules + Emulators config
- `.firebaserc` - Firebase project alias
- `backend/docker-compose.yml` - Local backend Docker setup
- `backend/.dockerignore` / `backend/.gcloudignore` - Deployment filters

## Platform Requirements

**Development:**
- Python 3.10+ with `venv`
- Node.js (version unspecified, managed by pnpm)
- pnpm package manager
- Firebase CLI with emulators (for local backend + frontend dev)
- Docker (for evolution-api WhatsApp service)
- Java Runtime (Firebase emulators requirement)
- Google Cloud SDK (for backend deployment)

**Production:**
- Backend: Google Cloud Run (containerized, port 8080, 1GB memory, 1 CPU, max 10 instances, 300s timeout)
- Frontend: Firebase Hosting (SPA with `**` rewrite to `index.html`)
- Database: Firebase Firestore (production)
- WhatsApp: Evolution API v2.3.7 (Docker container with PostgreSQL 15 + Redis)
- Container Registry: Google Container Registry (`gcr.io/gestio-digital/`)

---

*Stack analysis: 2026-05-19*
