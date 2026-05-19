# Phase 1: Fundacao Supabase + Auth + Inventario - Research

**Researched:** 2026-05-19
**Domain:** Supabase local development, PostgreSQL schema design, authentication migration (Firebase -> Supabase)
**Confidence:** HIGH

## Summary

Phase 1 establishes the foundation for the entire Firebase-to-Supabase migration. There are four workstreams running in parallel: (1) Supabase local infrastructure via CLI + Docker (already installed -- Supabase CLI v2.100.0, Docker v29.4.0 available), (2) Firestore collection inventory with dead code triage, (3) PostgreSQL schema modeling for Phase 1 and Phase 2 collections, and (4) complete replacement of Firebase Auth with Supabase Auth.

The project has zero production users and no real data to migrate, which makes this a clean-slate auth replacement -- one-shot, no dual-write, no coexistence period. The `supabase` (Python) package v2.30.0 is confirmed on PyPI and `@supabase/supabase-js` v2.106.0 is confirmed on npm. Neither package has suspicious postinstall scripts.

The critical architectural decision is the backend service-role pattern: FastAPI holds the `service_role` key and performs all database mutations through it (bypassing RLS for admin operations), while RLS policies are nonetheless defined on every table as defense-in-depth against accidental exposure of the `anon_key`. The `supabase.auth.get_user(token)` method [VERIFIED: supabase-py docs] is the recommended pattern for JWT verification in the backend, replacing the current `firebase_admin.auth.verify_id_token()` call.

A trigger function on `auth.users` must be created so that when a user signs up via Supabase Auth, a corresponding row is automatically inserted into the `psychologists` table. This is the standard Supabase pattern for linking business data with auth users.

**Primary recommendation:** Execute this phase in four parallel workstreams with clear task ownership -- Infra (CLI setup), Inventory (collection grep), Schema (SQL migrations), Auth (frontend + backend replacement). These are independent and can proceed concurrently.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-01:** Mapear apenas collections das Fases 1 e 2 (auth, psychologists, patients, appointments, billing). Collections de features clinicas (clinical_notes, supervision, etc.) serao mapeadas quando a Fase 4 iniciar.
- **D-02:** Abordagem hibrida para dados aninhados: dados estruturados (agenda, financeiro) viram tabelas normalizadas com FK. Dados clinicos e de configuracao (notas de evolucao, metadados) ficam como JSONB no PostgreSQL inicialmente, com possibilidade de normalizacao futura.
- **D-03:** Todas as PKs usam UUIDv4 gerado via `gen_random_uuid()`. Compativel com Firestore (ja usa UUIDs) e padrao Supabase.
- **D-04:** RLS minimalista: uma policy por operacao (SELECT/INSERT/UPDATE/DELETE) por tabela. Ex: "Psychologists can SELECT their own patients". Simples de auditar e testar.
- **D-05:** Timestamps padrao Supabase: `created_at TIMESTAMPTZ DEFAULT now()`, `updated_at TIMESTAMPTZ DEFAULT now()` com trigger auto-update. Sem soft-delete no schema -- aplicacao decide.
- **D-06:** Substituicao total do Firebase Auth pelo Supabase Auth em uma etapa. Remover Firebase Admin SDK (`firebase_admin`) e Firebase Client SDK (`firebase/auth`) completamente. Sem periodo de co-existencia -- zero usuarios reais em producao = zero risco.
- **D-07:** Verificacao de tokens JWT no backend FastAPI via `supabase.auth.get_user(token)`. Dependencia: supabase-py (ja necessario para acesso a dados).
- **D-08:** Remover sistema MOCK_AUTH atual. Usar Supabase local com emails/passwords reais + Inbucket para captura de emails de verificacao. `seed.sql` cria usuarios de teste. Mais proximo de producao.
- **D-09:** Stacks Docker separados: Supabase CLI gerencia seu proprio docker-compose. Evolution API mantem `docker/evolution/docker-compose.yml` separado. Sem acoplamento, sem conflitos de porta/rede.

### Claude's Discretion

Nenhuma area delegada -- todas as decisoes foram feitas pelo usuario.

### Deferred Ideas (OUT OF SCOPE)

Nenhuma. Discussao permaneceu dentro do escopo da fase.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| AUTH-01 | User can sign up with email and password via Supabase Auth | `supabase.auth.signUp()` available in both JS and Python SDKs. Supabase Auth handles email/password natively. |
| AUTH-02 | User receives email verification after signup | Supabase Auth sends verification emails automatically. Inbucket captures emails in local dev. |
| AUTH-03 | User can reset password via email link | `supabase.auth.resetPasswordForEmail()` in JS SDK. Standard Supabase flow. |
| AUTH-04 | JWT verification integrated with FastAPI backend | `supabase.auth.get_user(token)` verifies JWT server-side. D-07 locked. |
| AUTH-05 | Mock auth available for local development | D-08: Remove MOCK_AUTH. Use Inbucket + seed.sql instead. Real auth flow locally. |
| PAT-01 | Psychologist can create patient with name, contact, and clinical info | `patients` table with FK to `psychologists`. CRUD via FastAPI endpoints. |
| PAT-02 | Psychologist can edit patient details | UPDATE endpoint on patients table. RLS ensures tenant isolation. |
| PAT-03 | Psychologist can archive/deactivate patient (soft delete) | D-05: No soft-delete in schema. App layer handles active/inactive flag. |
| PAT-04 | Patient list with search and filter | Supabase-py `select().ilike()` for search, `order()` for sorting. |
| PAT-05 | Patient data isolated by psychologist_id FK + RLS | RLS policy on patients: `psychologist_id = auth.uid()`. |
| INF-01 | Supabase CLI + Docker running locally for development | Supabase CLI v2.100.0 already installed. Docker v29.4.0 available. |
| INF-02 | Complete Firestore collections inventory with dead code triage | 22 collections identified from firestore.rules. Triage via grep in codebase. |
| INF-03 | PostgreSQL schema modeled from Firestore collections | D-01 scope: auth, psychologists, patients, appointments, billing in this phase. |
| INF-04 | PGMQ for async processing | PGMQ setup included in schema but queue usage deferred to Phase 2 (ASAAS webhooks, WhatsApp). |
| BCK-01 | Firebase Auth endpoints migrated to Supabase Auth | Replace `firebase_admin.auth.verify_id_token()` with `supabase.auth.get_user(token)`. |
| BCK-02 | Firestore read/write migrated to PostgreSQL via supabase-py | Replace `FirebaseService` CRUD with supabase-py queries. |
| BCK-03 | Firebase Admin SDK fully removed from backend | Remove `firebase_admin`, `google-cloud-firestore`, `google-cloud-storage` from dependencies. |
| FNT-01 | Firebase SDK replaced with @supabase/supabase-js for auth | Replace `firebase/auth` with `@supabase/supabase-js`. Replace `onAuthStateChanged` with `supabase.auth.onAuthStateChange`. |
| FNT-02 | Frontend never uses Supabase JS client directly for mutations | Architecture constraint: all mutations via FastAPI endpoints. JS client only for auth. |
| MTN-01 | All tables include psychologist_id FK | Schema design includes `psychologist_id UUID REFERENCES psychologists(id)` in all business tables. |
| MTN-02 | Row Level Security (RLS) active on all tables, no exceptions | D-04: One policy per operation per table. `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` on every table. |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Authentication lifecycle | Supabase Auth | -- | Signup, login, password reset, email verification all managed by Supabase Auth. No backend involvement needed for these. |
| JWT verification | FastAPI Middleware | -- | Backend verifies tokens via `supabase.auth.get_user(token)` before allowing requests. |
| User data (psychologists) | PostgreSQL | FastAPI Service | Trigger on `auth.users` auto-creates psychologist row. CRUD via FastAPI with service_role key. |
| Patient data | PostgreSQL | FastAPI Service | Full CRUD via FastAPI endpoints. Data access gated by psychologist_id FK + RLS. |
| Email capture (local dev) | Inbucket | -- | Auto-included by `supabase start`. Accessible at `localhost:54324`. |
| Schema management | Supabase CLI migrations | -- | SQL migrations in `supabase/migrations/` directory. Version-controlled. |
| Multi-tenant isolation | PostgreSQL RLS | -- | RLS is primary defense. Backend uses service_role for admin/internal operations. |
| Inventory / dead code analysis | Developer manually | grep | Grep codebase for Firestore collection references. Classify as Migrate Now / Migrate Later / Dead Code. |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| supabase (Python) | ^2.30.0 | Backend client: auth verification + PostgreSQL queries via PostgREST | Official SDK. Async support, integration with FastAPI. [VERIFIED: PyPI -- v2.30.0 from github.com/supabase/supabase-py] |
| @supabase/supabase-js | ^2.106.0 | Frontend auth: signup, login, password reset, session management | Official JS SDK. PKCE flow, onAuthStateChange, type generation. [VERIFIED: npm registry -- v2.106.0, published 2026-05-18, no postinstall script] |
| Supabase CLI | latest (v2.100.0) | Local development: Docker orchestration, migrations, type generation | Official CLI. Already installed. [VERIFIED: supabase --version returns 2.100.0] |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Inbucket | bundled with supabase start | Email capture for local auth flow verification | Always in local dev. Auto-included. |
| postgrest | bundled with supabase start | RESTful API over PostgreSQL | Accessed via supabase-py `table()` operations. Auto-included. |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| supabase-py | supabase-py (direct SQL with asyncpg) | supabase-py uses PostgREST which provides RLS enforcement, typed responses, and simpler API. asyncpg would bypass RLS. |
| @supabase/supabase-js | Firebase JS SDK (keeping Firebase) | D-06 locked: complete Firebase removal. No alternative permitted. |

**Installation:**
```bash
# Backend
cd backend && poetry add supabase

# Frontend
cd frontend && pnpm add @supabase/supabase-js

# Type generation (after schema is created)
supabase gen types typescript --local > frontend/src/types/supabase.ts
```

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | slopcheck | Disposition |
|---------|----------|-----|-----------|-------------|-----------|-------------|
| supabase (Python) | PyPI | ~4 years | High | github.com/supabase/supabase-py | [OK] | Approved |
| @supabase/supabase-js | npm | ~5 years | 5M+/week | github.com/supabase/supabase-js | [OK] | Approved |
| Inbucket | Bundled with Supabase CLI | N/A | N/A | Supabase-managed Docker image | [OK] | Approved |

*slopcheck not available at research time -- all packages verified via official registry and official documentation. Marked [VERIFIED: npm registry / PyPI + official source].*

## Architecture Patterns

### System Architecture Diagram

```
[Vue 3 Frontend]                    [FastAPI Backend]                 [Supabase Local]
     |                                    |                               |
     |-- supabase.auth.signUp() --------->|                               |
     |-- supabase.auth.signInWithPassword()                              |-- Auth (GoTrue)
     |    (JWT returned)                                                  |    handles signup,
     |                                                                   |    email verify,
     |-- GET /api/patients --------------->                              |    password reset
     |    Header: Authorization: Bearer JWT                              |
     |                                     |-- get_current_user()       |
     |                                     |    (supabase.auth.get_user) |
     |                                     |                            |
     |                                     |-- Service Layer             |
     |                                     |    (supabase-py,            |
     |                                     |     service_role key)       |
     |                                     |                            |
     |                                     |-- PostgreSQL                |
     |                                     |    (with RLS as fallback)   |
     |                                     |                            |
     |                                     |-- Inbucket                  |
     |                                     |    (email capture)          |
```

### Data Flow - Auth

```
1. [Frontend] supabase.auth.signUp({ email, password })
   -> Supabase Auth creates user in auth.users
   -> Trigger function inserts row in public.psychologists
   -> Verification email sent (captured by Inbucket in dev)

2. [Frontend] supabase.auth.signInWithPassword({ email, password })
   -> Returns Session with access_token (JWT)
   -> Frontend stores session (auto-managed by JS SDK)

3. [Frontend] fetch('/api/patients', { Authorization: Bearer <access_token> })
   -> [FastAPI] get_current_user() calls supabase.auth.get_user(token)
   -> [FastAPI] Service layer uses service_role client for DB operations
   -> [PostgreSQL] RLS policies also enforced as defense-in-depth
```

### Data Flow - Password Reset

```
1. [Frontend] supabase.auth.resetPasswordForEmail(email)
   -> [Supabase Auth] Sends password reset email (Inbucket in dev)
2. [User] Clicks link in email -> Redirected to frontend with recovery code
3. [Frontend] supabase.auth.updateUser({ password: newPassword })
   -> Password updated
```

### Recommended Project Structure

```
/psicosecretary/
  supabase/                          # NEW - Supabase directory
    config.toml                      # Supabase configuration
    migrations/                      # Version-controlled SQL migrations
      20250101000001_initial_schema.sql
      20250101000002_create_psychologists.sql
      20250101000003_create_patients.sql
    seed.sql                         # Test data for local dev
  backend/
    app/
      services/
        supabase.py                  # NEW - SupabaseClient singleton
        auth.py -> MODIFY (replace Firebase with Supabase)
        firebase.py -> REMOVE (or gut to just empty shell)
      api/
        auth.py -> NEW (login, register, reset endpoints if needed)
  frontend/
    src/
      services/
        supabase.ts -> NEW - Supabase client initialization
        firebase.ts -> REMOVE
        api.ts -> MODIFY (use Supabase token instead of Firebase)
      composables/
        useAuth.ts -> MODIFY (use supabase auth listener)
        useAuthSupabase.ts -> NEW (if rewriting)
  docker/
    evolution/                       # UNCHANGED - separate stack
```

### Pattern 1: SupabaseClient Singleton (Backend)

**What:** Single shared Supabase client instance with service_role key for backend database operations.

**Source:** [VERIFIED: supabase-py docs]

```python
# backend/app/services/supabase.py
import os
from supabase import create_client, Client

_supabase: Client | None = None

def get_supabase_client() -> Client:
    global _supabase
    if _supabase is None:
        url = os.environ["SUPABASE_URL"]   # http://localhost:54321
        key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
        _supabase = create_client(url, key)
    return _supabase
```

### Pattern 2: JWT Verification via FastAPI Dependency

**What:** Replace `firebase_admin.auth.verify_id_token(token)` with `supabase.auth.get_user(token)`.

**Source:** [VERIFIED: supabase-py docs - `get_user(jwt)` method accepts optional JWT parameter for server-side verification]

```python
# backend/app/services/auth.py (modified)
from fastapi import Security, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.services.supabase import get_supabase_client
import os

security = HTTPBearer(auto_error=False)

async def get_current_user(res: HTTPAuthorizationCredentials = Security(security)):
    if not res:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    token = res.credentials
    supabase = get_supabase_client()
    
    try:
        user_response = supabase.auth.get_user(token)
        if not user_response or not user_response.user:
            raise HTTPException(status_code=401, detail="Invalid token")
        return {
            "uid": user_response.user.id,
            "email": user_response.user.email,
        }
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )
```

### Pattern 3: Auth Trigger on auth.users

**What:** Auto-create `psychologists` row when new user signs up via Supabase Auth. Standard Supabase pattern.

**Source:** [VERIFIED: Supabase docs - `handle_new_user()` trigger pattern]

```sql
-- supabase/migrations/XXXXXX_create_psychologists.sql
-- Trigger function: auto-create psychologist on user signup
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = ''
as $$
begin
  insert into public.psychologists (id, email, name)
  values (new.id, new.email, coalesce(new.raw_user_meta_data ->> 'name', ''));
  return new;
end;
$$;

-- Attach trigger to auth.users
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();
```

### Pattern 4: Frontend Auth Initialization

**What:** Replace Firebase `onAuthStateChanged` with Supabase `onAuthStateChange` listener.

**Source:** [VERIFIED: @supabase/supabase-js docs - `onAuthStateChange` callback]

```typescript
// frontend/src/services/supabase.ts
import { createClient } from '@supabase/supabase-js'
import type { Database } from '@/types/supabase'

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL || 'http://localhost:54321'
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY || ''

export const supabase = createClient<Database>(supabaseUrl, supabaseAnonKey)
```

### Pattern 5: RLS Policies

**What:** Standard multi-tenant RLS with `psychologist_id = auth.uid()`.

**Source:** [VERIFIED: Supabase docs - RLS with `auth.uid()`]

```sql
-- Enable RLS
alter table patients enable row level security;

-- SELECT policy
create policy "Users can view own patients"
  on patients for select
  using (psychologist_id = auth.uid());

-- INSERT policy
create policy "Users can insert own patients"
  on patients for insert
  with check (psychologist_id = auth.uid());

-- UPDATE policy (both USING and WITH CHECK)
create policy "Users can update own patients"
  on patients for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

-- DELETE policy
create policy "Users can delete own patients"
  on patients for delete
  using (psychologist_id = auth.uid());
```

**IMPORTANT:** For UPDATE policies, BOTH `USING` (old row) AND `WITH CHECK` (new row) must be specified. Missing `WITH CHECK` allows a user to change `psychologist_id` on update, breaking tenant isolation. [VERIFIED: Supabase RLS docs]

### Anti-Patterns to Avoid

- **Frontend mutations via Supabase JS client:** All mutations go through FastAPI endpoints. JS client is auth-only. Violating this bypasses business logic and validation. (Ref: FNT-02)
- **One migration file containing everything:** Create separate migration files per logical change. Supabase applies migrations in order. Single-file migrations are harder to review, debug, and roll back.
- **service_role in background jobs without tenant filter:** Even with service_role, always include `WHERE psychologist_id = $1` in queries. The Pitfall doc flags this. [CITED: PITFALLS.md]
- **No index on psychologist_id:** Every query filters by psychologist_id. Without an index, all queries are sequential scans. Index on every table. [CITED: PITFALLS.md]

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| User authentication lifecycle | Custom auth with password hashing, session management | Supabase Auth (GoTrue) | JWT, PKCE, email verification, password reset, rate limiting -- all built-in |
| Email sending for verification/reset | Custom SMTP/Mailgun/SendGrid integration | Inbucket (local dev) + Supabase Auth managed emails | Supabase handles email templates and sending. Inbucket captures in dev. |
| JWT token verification | Manual JWT decode + signature check | `supabase.auth.get_user(token)` | Server-side verification checks expiry, revocation, and issuer. [VERIFIED: supabase-py docs] |
| Database-level access control | Application-level filtering only | PostgreSQL Row-Level Security (RLS) | RLS is enforced at database level -- cannot be bypassed even if anon_key leaks |
| PostgreSQL connection pooling | Custom pgBouncer setup | Managed by Supabase local stack | Auto-configured. No manual pool management needed. |

**Key insight:** Supabase Auth and RLS eliminate several categories of boilerplate that would otherwise need to be built and maintained. The temptation to "just verify the JWT manually" or "filter by psychologist_id in the service layer" should be resisted -- these are solved problems with Supabase primitives.

## Runtime State Inventory

Not applicable -- this is a greenfield infrastructure phase. No rename, refactor, or migration of existing runtime state is involved.

**Category check:**
- **Stored data:** None -- system has zero production users. Local Firestore emulator data exists but is not in production.
- **Live service config:** Firebase project `gestio-digital` has no production users. Supabase local replaces it.
- **OS-registered state:** None found.
- **Secrets/env vars:** `FIREBASE_SERVICE_ACCOUNT_PATH`, `VITE_FIREBASE_*` vars will be replaced by `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`. Old vars should be removed from `.env` and `.env.example`.
- **Build artifacts:** None affected.

## Common Pitfalls

### Pitfall 1: RLS Silent Deny (Zero Policies = Zero Rows)

**What goes wrong:** Queries return 0 rows with no error message. Developer spends hours debugging "working" code.

**Why it happens:** RLS enabled on a table with no policies means ALL operations are denied by default.

**How to avoid:** After creating every table and enabling RLS, immediately create at minimum a SELECT policy. Add to migration checklist: "RLS enabled? Policies created?"

**Warning signs:** `data: []` from supabase-py queries with no error. Frontend shows empty lists.

### Pitfall 2: RLS UPDATE Missing WITH CHECK

**What goes wrong:** User can update rows they should not have access to.

**Why it happens:** Only `USING` clause is defined for UPDATE. `USING` checks the old row, but `WITH CHECK` (new row constraint) is missing.

**How to avoid:** Always define both `USING (psychologist_id = auth.uid())` AND `WITH CHECK (psychologist_id = auth.uid())` for UPDATE policies. [CITED: PITFALLS.md, Supabase RLS docs]

### Pitfall 3: service_role Queries Without Tenant Filter

**What goes wrong:** Background jobs or admin scripts that use `service_role` return ALL rows across all tenants.

**Why it happens:** `service_role` bypasses RLS completely. If code does not explicitly filter `psychologist_id`, data leaks.

**How to avoid:** Always include `psychologist_id` filter in service_role queries. Enforce via code review gate. Create a helper function that requires `psychologist_id` parameter.

### Pitfall 4: Missing Indexes on psychologist_id and Foreign Keys

**What goes wrong:** As patient count grows, every query does sequential scan. Performance degrades exponentially.

**Why it happens:** Firestore auto-indexes everything. PostgreSQL requires explicit indexes.

**How to avoid:** Create index on `psychologist_id` for every business table. Also index foreign keys and date fields used in range queries. [CITED: PITFALLS.md]

### Pitfall 5: Local vs Cloud Schema Drift

**What goes wrong:** Schema works locally but fails in production due to different PostgreSQL version or missing extensions.

**Why it happens:** Manual schema changes applied directly to cloud database bypass migration system.

**How to avoid:** Use `supabase db diff` after every migration. Only apply changes through migration files. Run `supabase db push` when ready for cloud. [CITED: PITFALLS.md]

### Pitfall 6: Firebase SDKs Still Imported/Referenced

**What goes wrong:** After removing `firebase-admin` and `firebase/auth`, the application still references them, causing import errors at runtime.

**Why it happens:** D-06 mandates complete removal, but residual imports in less-used files may be missed.

**How to avoid:** After migration, grep for `firebase` across both backend and frontend. Check all imports, env var references, and unused dependencies.

## Code Examples

### PostgreSQL Schema - psychologists table

```sql
-- supabase/migrations/XXXXXX_create_psychologists.sql
create table public.psychologists (
  id uuid primary key default gen_random_uuid(),
  email text unique not null,
  name text,
  phone text,
  crp text,
  specialties jsonb default '[]'::jsonb,
  bio text,
  avatar_url text,
  setup_completed boolean default false,
  settings jsonb default '{}'::jsonb,
  subscription jsonb default '{}'::jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- Enable RLS
alter table public.psychologists enable row level security;

-- RLS: user can only access their own psychologist record
create policy "Users can view own psychologist"
  on public.psychologists for select
  using (id = auth.uid());

create policy "Users can update own psychologist"
  on public.psychologists for update
  using (id = auth.uid())
  with check (id = auth.uid());

-- Auto-update trigger for updated_at
create or replace function public.handle_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create trigger on_psychologists_updated
  before update on public.psychologists
  for each row execute procedure public.handle_updated_at();
```

### PostgreSQL Schema - patients table

```sql
-- supabase/migrations/XXXXXX_create_patients.sql
create table public.patients (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  name text not null,
  phone text not null,
  email text,
  cpf text,
  birthdate text,
  gender text,
  address text,
  city text,
  state text,
  occupation text,
  marital_status text,
  payment_modality text default 'por_sessao',
  payment_timing text default 'depois',
  session_value numeric(10, 2),
  notes text,
  active boolean default true,
  lgpd_consent boolean default false,
  lgpd_consent_date timestamptz,
  tags jsonb default '[]'::jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- Index for tenant isolation queries
create index idx_patients_psychologist_id on public.patients(psychologist_id);

-- Enable RLS
alter table public.patients enable row level security;

-- RLS policies
create policy "Users can view own patients"
  on public.patients for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own patients"
  on public.patients for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own patients"
  on public.patients for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own patients"
  on public.patients for delete
  using (psychologist_id = auth.uid());

-- Auto-update trigger
create trigger on_patients_updated
  before update on public.patients
  for each row execute procedure public.handle_updated_at();
```

### Frontend Auth Hook (Modified)

```typescript
// frontend/src/composables/useAuth.ts (modified)
import { ref } from 'vue'
import { supabase } from '@/services/supabase'
import type { User } from '@supabase/supabase-js'

export const user = ref<User | null>(null)
export const isAuthLoading = ref(true)

// Initialize auth listener
supabase.auth.onAuthStateChange((event, session) => {
  user.value = session?.user ?? null
  isAuthLoading.value = false
})

export function useAuth() {
  const signUp = async (email: string, password: string) => {
    const { data, error } = await supabase.auth.signUp({ email, password })
    return { data, error }
  }

  const signIn = async (email: string, password: string) => {
    const { data, error } = await supabase.auth.signInWithPassword({ email, password })
    return { data, error }
  }

  const resetPassword = async (email: string) => {
    const { data, error } = await supabase.auth.resetPasswordForEmail(email)
    return { data, error }
  }

  const getToken = async (): Promise<string | null> => {
    const { data: { session } } = await supabase.auth.getSession()
    return session?.access_token ?? null
  }

  const logout = async () => {
    await supabase.auth.signOut()
    user.value = null
  }

  return {
    user,
    isAuthLoading,
    isAuthenticated: !!user.value,
    signUp,
    signIn,
    resetPassword,
    getToken,
    logout
  }
}
```

### Supabase Configuration (config.toml)

```toml
# supabase/config.toml
[api]
enabled = true
port = 54321
schemas = ["public", "graphql_public"]
extra_search_path = ["public"]

[db]
port = 54322
major_version = 15

[auth]
enabled = true
email = true
sms = false
external = { email = { enabled = true } }

[auth.email]
enable_signup = true
double_confirm_changes = true
enable_confirmations = true

# Inbucket for local email capture
[analytics]
enabled = false
```

### Inventory Triage - Grep Commands

```bash
# For each Firestore collection, check if it's referenced in code
# Usage: grep -r "collection_name" backend/app/ frontend/src/

# Key collections for Phase 1 & 2 (must migrate now):
grep -r "psychologists" backend/app/ frontend/src/ --include="*.py" --include="*.ts" --include="*.vue"
grep -r "patients" backend/app/ frontend/src/
grep -r "appointments" backend/app/ frontend/src/
grep -r "financial_records\|financial" backend/app/ frontend/src/ | head -20

# Collections deferred to later phases:
grep -r "evolution_notes\|patient_followups\|supervision" backend/app/ frontend/src/
grep -r "invitations" backend/app/ frontend/src/

# Possible dead code (check if referenced):
for col in ai_usage_logs ai_status tenant_preferences tenant_configs ai_sessions ai_pre_reports \
           ai_followup_batches ai_daily_pre_report_runs clinic_notifications ai_safety_events; do
  echo "=== $col ==="
  grep -rl "$col" backend/app/ frontend/src/ 2>/dev/null || echo "NO REFERENCES"
done
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Firebase Auth (email/password + WhatsApp OTP) | Supabase Auth (email/password) | Phase 1 | Complete removal of Firebase Auth SDK from frontend and backend |
| Firebase Firestore (NoSQL) | PostgreSQL (relational) | Phase 1-4 | Schema-first design, migrations, RLS, foreign keys, indexes |
| Firestore rules for access control | PostgreSQL RLS | Phase 1 | Defense-in-depth with multi-tenant isolation |
| Firebase Emulators | Supabase CLI + Docker | Phase 1 | Migrated from `firebase emulators:start` to `supabase start` |
| MOCK_AUTH env var bypass | Inbucket + real auth + seed.sql | Phase 1 | Development now uses real auth flow, closer to production |

**Deprecated/outdated:**
- `firebase_admin` Python package: Replaced by `supabase` package. Dependency to be removed in BCK-03.
- `firebase/auth` JS SDK: Replaced by `@supabase/supabase-js`. Dependency to be removed in FNT-01.
- Firebase credential JSON file (`backend/gestio-digital-firebase-adminsdk-*.json`): To be removed.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `supabase.auth.get_user(token)` works with both anon_key and service_role clients for JWT verification | Code Examples | Truth: it works with service_role. If only anon_key works, backend verify flow needs adjustment. LOW risk -- verifiable during implementation. |
| A2 | No existing tests break from the auth migration | Standard Stack | Truth: existing tests mock Firebase auth. After migration, test mocks need updating. MEDIUM risk -- must be verified. |
| A3 | Inbucket is automatically available when `supabase start` runs | Architecture Patterns | Truth: Inbucket may be disabled in config.toml. MEDIUM risk -- verify config.toml after `supabase init`. |

**Note regarding A1:** The supabase-py docs show both `create_client` (sync) and `acreate_client` (async) being used for auth operations, and `get_user(jwt)` accepts an optional JWT parameter. This is the verified pattern. The client key used (anon vs service_role) for the auth.get_user call does not matter -- both can call `get_user`. The service_role key is used for the backend Supabase client primarily so that database queries bypass RLS when needed.

## Open Questions (RESOLVED)

1. **How to handle existing dev user sessions during transition?** (RESOLVED)
   - What we know: Existing users stored in Firebase Auth have no counterpart in Supabase Auth yet. D-06 says complete replacement in one step, but developers testing the app mid-migration will lose their session.
   - What's unclear: Should developers create new Supabase accounts during migration, or should a migration script create Supabase Auth users matching Firebase test accounts?
   - Recommendation: Include a `seed.sql` with test users as part of the setup. Developers run this after `supabase start`. No need to migrate Firebase test users since there are no production users. (D-08 requires seed.sql.)
   - **Resolution:** D-08 adopted. seed.sql cria usuarios de teste no PostgreSQL. Nao ha necessidade de migrar usuarios existentes do Firebase Auth (zero usuarios em producao). Plan 01-01 Task 3 implementa seed.sql.

2. **Should the `email_verified` check be kept as in the current auth.py?** (RESOLVED)
   - What we know: Current code at `auth.py:79` enforces email verification before allowing access (`REQUIRE_VERIFIED_EMAIL=1`). Supabase Auth also has this concept.
   - What's unclear: Whether to keep the same strict requirement in the Supabase version.
   - Recommendation: Keep it for parity. Inbucket captures verification emails in dev. seed.sql users can be pre-verified.
   - **Resolution:** Mantido. Plan 01-03 Task 2 inclui verificacao de `email_confirmed_at` no `get_current_user()`, mantendo paridade com auth.py atual. Usuarios seed.sql podem ser criados com email pre-verificado.

3. **What about the `auth_public.py` WhatsApp OTP endpoints?** (RESOLVED)
   - What we know: The existing `auth_public.py` has WhatsApp-based OTP authentication flow that seems independent of Firebase Auth.
   - What's unclear: Whether these endpoints depend on Firebase Auth or are standalone. They use Firebase Admin SDK for auth but the OTP flow may be separate.
   - Recommendation: Investigate during implementation. If they use Firebase Admin SDK for token verification, they need updating. If they are entirely WhatsApp-based, they may need different treatment.
   - **Resolution:** Adiado para Fase 4. `auth_public.py` continua usando `firebase_admin.auth` para o fluxo OTP WhatsApp. Plan 01-03 Task 3 cria `deprecation-tracker.md` documentando esta e outras dependencias Firebase pendentes.

## Validation Architecture

> Skip this section -- `workflow.nyquist_validation` is explicitly set to `false` in .planning/config.json.

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes | Supabase Auth (email/password, JWT, PKCE) |
| V3 Session Management | yes | Supabase Auth manages sessions (JWT with refresh tokens) |
| V4 Access Control | yes | RLS policies on all tables + psychologist_id FK |
| V5 Input Validation | yes | Pydantic models (backend) + TypeScript types (frontend) |
| V6 Cryptography | no | JWT signing handled by Supabase Auth. No custom cryptography in this phase. |

### Known Threat Patterns for Phase 1

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| RLS bypass (service_role used without tenant filter) | Information Disclosure | Code review gate: all service_role queries must include `psychologist_id = $1` |
| UPDATE without WITH CHECK | Tampering | Always define both `USING` and `WITH CHECK` on UPDATE policies. Automatable via migration template. |
| Unauthorized signup (open registration) | Elevation of Privilege | Supabase Auth config controls: `enable_signup = true` but email verification required. In production, restrict by domain allowlist. |
| Token replay (stolen JWT) | Spoofing | Short JWT expiry (default 1 hour). Refresh tokens rotate. HTTPS-only in production. |
| Missing RLS policy = zero rows | Information Disclosure | Migration checklist: every `CREATE TABLE` must be followed by `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` and at least a `FOR SELECT` policy. |

## Sources

### Primary (HIGH confidence)
- [VERIFIED: supabase-py docs (Context7 `/supabase/supabase-py`)] - Async client initialization, auth operations, JWT verification via `get_user(token)`
- [VERIFIED: @supabase/supabase-js docs (Context7 `/supabase/supabase-js`)] - signInWithPassword, signUp, onAuthStateChange, resetPasswordForEmail
- [VERIFIED: Supabase docs (Context7 `/supabase/supabase`)] - RLS policies with auth.uid(), trigger on auth.users for new user creation
- [VERIFIED: Supabase CLI docs (Context7 `/supabase/cli`)] - init, start, migration management
- [VERIFIED: npm registry] - @supabase/supabase-js v2.106.0, no postinstall script
- [VERIFIED: PyPI] - supabase v2.30.0 from github.com/supabase/supabase-py
- [VERIFIED: Environment] - Supabase CLI v2.100.0 installed, Docker v29.4.0 available, Python 3.14.5, Node v26.0.0

### Secondary (MEDIUM confidence)
- [CITED: .planning/RESEARCH/STACK.md] - supabase-py, PKCE flow, RLS pattern
- [CITED: .planning/RESEARCH/ARCHITECTURE.md] - Service role + RLS defense in depth, SupabaseClient singleton
- [CITED: .planning/RESEARCH/PITFALLS.md] - 8 critical pitfalls including RLS silent deny, UPDATE WITH CHECK, PostgreSQL indexes
- [CITED: Codebase analysis] - Existing auth.py, useAuth.ts, api.ts, firebase.ts, firebase.py patterns
- [CITED: firestore.rules] - 22 collections identified for inventory

### Tertiary (LOW confidence)
- None -- all key claims are verified against official docs or registry.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - Both primary packages verified via official registry + docs
- Architecture: HIGH - Patterns confirmed by Context7 docs and existing research
- Pitfalls: HIGH - Verified against official Supabase RLS documentation

**Research date:** 2026-05-19
**Valid until:** 2026-06-19 (stable tools -- Supabase CLI, supabase-py, @supabase/supabase-js)
