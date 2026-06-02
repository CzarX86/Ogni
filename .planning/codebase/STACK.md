# Technology Stack

**Analysis Date:** 2026-06-01

## Languages

**Primary:**
- Python 3.10+ - Backend API (`backend/app/`)
- TypeScript ~5.9 - Frontend application (`frontend/src/`)

**Secondary:**
- SQL - Supabase PostgreSQL migrations (`supabase/migrations/`)
- HTML/CSS - Vue SFC templates, Tailwind CSS styling

## Runtime

**Environment:**
- Backend: Python 3.10+ via Uvicorn ASGI server (`uvicorn app.main:app --reload`)
- Frontend: Browser-based Vue 3 SPA via Vite dev server

**Package Manager:**
- Backend: Poetry (defined in `backend/pyproject.toml`)
- Frontend: pnpm (lockfile at `pnpm-lock.yaml`)

## Frameworks

**Core:**
- FastAPI ^0.109.0 - Backend REST API framework (`backend/app/main.py`)
- Uvicorn ^0.27.0 - ASGI server
- Vue 3 ^3.5.24 - Frontend SPA framework (`frontend/package.json`)
- Vue Router ^4.6.4 - Frontend routing with auth guards (`frontend/src/router/index.ts`)
- Vite ^7.2.4 - Frontend build tool and dev server (`frontend/vite.config.ts`)

**AI/Agent:**
- Agno ^2.4.7 - Multi-agent orchestration framework (`backend/app/agents/`)
- OpenAI ^2.16.0 - LLM API client (through Agno framework)

**Testing:**
- Pytest ^8.0 - Backend unit/integration tests (`backend/pyproject.toml`)
- Pytest-asyncio ^0.23 - Async test support
- Pytest-cov ^5.0 - Coverage reporting
- Httpx ^0.27 - HTTP test client

**Build/Dev:**
- Tailwind CSS ^4.1 - Utility-first CSS (`frontend/vite.config.ts` with `@tailwindcss/vite`)
- Vue-TSC ^3.1 - Vue TypeScript compiler
- Vite-plugin-pwa ^1.2 - PWA with injectManifest strategy
- Reka UI ^2.8 - Vue 3 headless UI primitives (Radix port)

## Key Dependencies

**Critical Backend:**
- `fastapi==0.109.0` - Core web framework
- `agno==2.4.7` - AI agent orchestration framework
- `supabase-py` (via `supabase` package) - PostgreSQL client with service_role key
- `openai==2.16.0` - LLM API client
- `pydantic==2.6.0` - Data validation/schemas
- `PyJWT==2.x` - JWT token verification + custom token generation
- `APScheduler==3.x` - Background job scheduling (AsyncIOScheduler)
- `httpx==0.27.0` - Async HTTP client (Evolution API, Supabase JWKS)
- `pywebpush==2.0.3` - Web Push notifications (VAPID)
- `python-dotenv==1.0.0` - Environment variable loading
- `tenacity==9.1.4` - Retry logic for external API calls
- `email-validator==2.3.0` - Email validation
- `python-multipart` - Form data parsing (inferred)
- `cryptography` - JWKS public key parsing for ES256/RS256 JWT verification

**Critical Frontend:**
- `vue@3.5.24` - SPA framework
- `vue-router@4.6.4` - Client-side routing
- `@supabase/supabase-js@2.106.0` - Supabase client SDK
- `reka-ui@2.8.0` - Headless UI component primitives
- `tailwindcss@4.1.18` - Utility-first CSS framework
- `@tailwindcss/vite@4.1.18` - Tailwind Vite plugin
- `lucide-vue-next@0.563.0` - Icon library
- `@vueuse/core@14.1.0` - Composition API utilities
- `vue-sonner@2.0.9` - Toast notifications
- `class-variance-authority@0.7.1` + `clsx@2.1.1` + `tailwind-merge@3.4.0` - Styling utilities
- `vite-plugin-pwa@1.2.0` - PWA support
- `markdown-it@14.1.0` - Markdown rendering in chat
- `@fullcalendar/vue3@6.1.20` - Calendar component
- `@fullcalendar/core`, `@fullcalendar/daygrid`, `@fullcalendar/timegrid`, `@fullcalendar/interaction` - Calendar plugins
- `@internationalized/date@3.10.1` - Date handling
- `typescript@5.9.3` - Type checking

## Configuration

**Environment:**
- Backend: `.env` file loaded via `python-dotenv` at startup (`backend/app/main.py`)
- Frontend: `VITE_*` env vars read by Vite at build time
- Dev defaults: `VITE_SUPABASE_URL=http://localhost:54321`, `VITE_API_URL=http://localhost:8000`

**Key configs required (backend):**
- `SUPABASE_URL` - Supabase project URL
- `SUPABASE_SERVICE_ROLE_KEY` - Backend DB access
- `SUPABASE_JWT_SECRET` - JWT verification + WhatsApp token generation
- `EVOLUTION_API_URL` / `EVOLUTION_API_KEY` - WhatsApp provider
- `OPENAI_API_KEY` - AI provider (through Agno)
- `ASAAS_API_KEY` - Payment gateway

**Key configs required (frontend):**
- `VITE_SUPABASE_URL` - Supabase project URL
- `VITE_SUPABASE_ANON_KEY` - Supabase anonymous key
- `VITE_API_URL` - Backend API endpoint

**Build:**
- `frontend/vite.config.ts` - Vite + Vue + Tailwind + PWA plugins
- `frontend/tsconfig.json` + `tsconfig.app.json` + `tsconfig.node.json` - TypeScript config with `@/` path alias
- `frontend/vite.config.ts` has manual chunk splitting (vendor-vue, vendor-ui, vendor-icons, vendor-firebase)

## Platform Requirements

**Development:**
- Python 3.10+ with Poetry venv
- Node.js 20+ (managed by pnpm)
- pnpm package manager
- Docker (for Supabase local stack via `supabase start`)
- Supabase CLI

**Production:**
- Backend: Python ASGI host (Uvicorn)
- Frontend: Firebase Hosting (`psicosecretary.web.app`)
- Database: Supabase Cloud PostgreSQL
- Auth: Supabase Auth (JWT-based)
- WhatsApp: Evolution API (self-hosted Docker)
- Payments: ASAAS (external API)

---

*Stack analysis: 2026-06-01*
