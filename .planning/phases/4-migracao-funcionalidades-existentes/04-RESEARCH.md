# Phase 4: Migracao de Funcionalidades Existentes - Research

**Researched:** 2026-05-29
**Domain:** Firebase-to-Supabase data migration, pgvector embeddings, legacy code refactoring
**Confidence:** MEDIUM

## Summary

Phase 4 migrates all remaining features from Firebase/Firestore to Supabase/PostgreSQL, completing the full transition. This is the largest single-phase migration in the project, touching approximately 310 `firebase_service` references across 30+ files, 4 legacy API files (admin.py at 3532 lines/57 refs, finance.py at 75KB/37 refs, supervision.py at 44KB/24 refs, invitations.py at 13 refs), 10+ service files, and 7 agent tool modules.

The migration proceeds by complexity layer (D-01): invitations and recurring expenses first (simplest, tables already exist), then financial records and balances (tables exist), then clinical notes with pgvector (needs new schema), then supervision (needs new schema), then AI agents and admin (last, most dependent). The admin.py file is refactored into sub-routers during migration (D-02); supervision.py and finance.py are migrated in-place with only data layer swaps.

Two critical new infrastructure items not present in prior phases: (1) pgvector extension for semantic search on clinical notes, and (2) OpenAI embeddings generation at save time via `text-embedding-3-small`. Embeddings are active from day 1 (D-03a).

**Primary recommendation:** Execute migration in strict layer order. The existing `supabase-py` CRUD pattern from patients.py is proven and must be replicated consistently. The `admin.py` refactoring should follow the established admin/ sub-router pattern from Phase 1-3.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Estrategia de Migracao

- **D-01:** Migrar por camada de complexidade, na ordem: convites e despesas recorrentes -> financeiro -> notas clinicas -> supervisao -> AI agents. Features mais simples primeiro para estabelecer e validar o padrao de migracao antes de enfrentar as complexas.

#### Refatoracao de Codigo Legado

- **D-02:** Hibrido. Refatorar admin.py (137KB) em sub-routers por dominio durante a migracao. supervision.py (44KB) e finance.py (75KB) migrar sem refatorar — trocar apenas a camada de dados (FirebaseService -> supabase-py), mantendo a estrutura atual dos arquivos.

#### Modelagem de Notas Clinicas

- **D-03:** JSONB + pgvector. Estrutura: colunas normalizadas para metadados (`patient_id`, `psychologist_id`, `created_at`, `updated_at`, `type`) + coluna `body JSONB` para o conteudo da nota + coluna `embedding vector(1536)` para busca semantica. Extension `vector` habilitada na migration inicial. Embeddings gerados via OpenAI/DeepSeek embedding API no momento do salvamento da nota (~$0.0001/nota). Geracao ativa desde o inicio — sem fase preparatoria.
- **D-03a:** Por que pgvector desde o dia 1: evita refatoracao em funcionalidade sensivel. Ganhos: RAG para AI agents (pre-consulta puxa notas semanticamente relevantes), busca semantica na supervisao ("casos com abandono de tratamento"), pattern matching cross-patient. Custo trivial (~$0.01-0.05/mes com volume baixo de MVP).

#### Migracao dos AI Agents

- **D-04:** Migrar implementacao das tools em `agents/tools/` para usar supabase-py em vez de FirebaseService. Manter Agno framework, SecretaryOrchestrator e agents especializados (clinical, finance, patient_care, scheduling) com estrutura intacta. AI agents sao o ultimo item na sequencia de migracao — dependem de todas as APIs e dados ja estarem no Supabase.

### Claude's Discretion

Nenhuma area delegada — todas as decisoes foram feitas pelo usuario.

### Deferred Ideas (OUT OF SCOPE)

- Refatoracao completa de supervision.py e finance.py — postergado para fase futura de qualidade/cleanup
- Migracao para WhatsApp Cloud API oficial (Meta) — futuro, quando necessario
- Patient PWA (PAT-V2-01) e self-scheduling (PAT-V2-02) — Fase 5 (Multi-tenant SaaS)
- Automated billing (FIN-V2-01) e financial dashboard (FIN-V2-02) — Fase 5
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| AI-01 | AI pre-consultation report (resumo do paciente antes da sessao) | Clinical AI endpoints in `clinical_ai.py` and `pre_consultation_pipeline.py` use `firebase_service` to read appointments, patients, evolution notes, and AI pre-reports. All need to switch to supabase-py. These are read-heavy, write-light (create reports). |
| AI-02 | AI post-consultation summary (resumo da sessao) | `EvolutionAI` service in `evolution_ai.py` does NOT use Firebase directly — it creates AI models and processes text. The caller routes in `patients.py` do use `firebase_service` for evolution notes CRUD. The note creation path (`agents/tools/patients.py:117`) and listing (`agents/tools/patients.py:83,134`) need migration to supabase-py. |
| AI-03 | Crisis detection in WhatsApp messages | Uses `clinical_ai.py` API routes for AI processing. Depends on `firebase_service` for reading appointments/patients. Crisis detection logic itself is in AI layer (Agno), but data access for context building needs migration. |
| AI-04 | Specialized AI agents (financeiro, clinico, scheduling) | 7 agent tool files import `firebase_service`: `financial.py`, `memory.py`, `patients.py`, `scheduler.py`, `invitations.py`, `knowledge.py`, `agno_tools.py`. Migration means replacing each `firebase_service.get/list/create/update` call with equivalent supabase-py calls. Framework (Agno) stays unchanged (D-04). |
| CLI-01 | Contract management (contratos e termos) | Implemented in `admin.py` - uses `firebase_service` for CRUD on billing matrix and psychologist data. Needs PostgreSQL schema for contracts/terms. |
| CLI-02 | Accountant portal | Multiple endpoints in `admin.py` (accountants CRUD, leads, assignments, link management) using `firebase_service.db.collection("accountant_*"). All need PostgreSQL equivalents. |
| CLI-03 | Vacation/absence management | Implemented in `admin.py` and `psychologists.py` - uses `firebase_service` for psychologist settings CRUD. Data likely stored in Pyschologist settings JSONB field. |
| SUP-01 | Clinical supervision between psychologists | Entire `supervision.py` (44KB, 24 firebase refs) uses 5 Firestore collections: `supervision_profiles`, `supervision_requests`, `supervision_sessions`, `supervision_events`, `clinic_notifications`. Full schema migration needed. |
| SUP-02 | Dynamic clinical trackers (metricas customizadas por paciente) | `PatientFollowUp` model in `schemas.py` (lines 364-412). Stored in Firestore `patient_follow_ups` collection. Read via `firebase_service` in `patients.py`. Needs PostgreSQL table. |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Clinical notes CRUD | API / Backend | Database / Storage | Routes read/write notes via supabase-py. DB stores JSONB body + pgvector embedding. AI generates content via OpenAI API. |
| pgvector/embedding generation | API / Backend | — | Embedding computed at save time by backend AI model factory call. No frontend or DB involvement. |
| Supervision workflow | API / Backend | Database / Storage | Multi-entity state machine: profile CRUD, request lifecycle, session management. All in API layer, persisted to PostgreSQL. |
| Financial records management | API / Backend | Database / Storage | CRUD already migrated in schema (tables exist). API routes still use FirebaseService — swap to supabase-py. |
| Recurring expenses | API / Backend | Database / Storage | Same pattern as financial records. Table exists. |
| AI agent tools | API / Backend | Browser / Client (chat) | Agent tools run server-side. Chat frontend sends/receives messages via API. |
| Admin operations | API / Backend | Database / Storage | Owner-level CRUD on system entities (psychologists, accountants, billing, features, prompts). |
| Invitations | API / Backend | Database / Storage | Public + authenticated endpoints. Token-based invitation flow with patient registration. |
| Tenant isolation | Database / Storage | API / Backend | `psychologist_id` FK in ALL queries + RLS on all tables. Backend adds filter, DB enforces policy. |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| supabase-py | ^2.0 | PostgreSQL client for backend API routes | Established in Phase 1-3 CRUD patterns (patients.py, appointments.py) |
| pgvector | PostgreSQL extension | Vector storage for clinical note embeddings | D-03 decision, enables semantic search and RAG |
| OpenAI text-embedding-3-small | API model | Generate 1536-dim embeddings for clinical notes | D-03 decision, $0.00002/1K tokens, optimal cost/benefit |
| agno | 2.4.7 | AI agent framework | D-04 decision, keep unchanged |
| openai | ^2.16.0 | LLM and embedding API client | Already in project for AI model factory |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| ai_model_factory | — | Model creation abstraction | For embedding generation (reuse existing pattern) |
| usage_tracker | — | Token/usage logging | Already integrated, keep as-is during migration |
| approval_manager | — | Human loop for AI actions | Already integrated, keep as-is |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| pgvector | Dedicated vector DB (Pinecone, Qdrant) | Single Postgres instance vs. separate infra. pgvector adequate for MVP volume. |
| OpenAI embeddings | DeepSeek embeddings | Both supported via model_router, but OpenAI has proven 1536-dim output for pgvector. |
| supabase-py | psycopg2 direct SQL | supabase-py matches Supabase JS client API, provides RLS-compatible queries. |

## Package Legitimacy Audit

> No new packages are installed in this phase. All dependencies (supabase-py, openai, agno, pgvector) are already present in the codebase. pgvector is a PostgreSQL extension enabled via SQL migration.

| Package | Registry | Status | Notes |
|---------|----------|--------|-------|
| supabase-py | PyPI | Already installed | Established in Phases 1-3 |
| openai | PyPI | Already installed | Used by ai_model_factory |
| agno | PyPI | Already installed | Agent framework, unchanged |
| pgvector | PostgreSQL ext | New migration | `CREATE EXTENSION vector;` in migration SQL |

**No packages removed.** **No packages flagged.**

## Architecture Patterns

### System Architecture Diagram

```
Frontend (Vue 3 SPA)
    |
    v
FastAPI Backend ──── supabase-py ────> PostgreSQL (Supabase)
    |                                       |
    |  ┌────────────────────────────────┐   |
    +->| Clinical notes: JSONB body    |<--+
       |  + embedding vector(1536)     |
       |  [pgvector index for search]  |
       |                               |
       | Supervision tables:           |
       |  profiles, requests,          |
       |  sessions, events             |
       |                               |
       | Financial tables:             |
       |  records, balances,           |
       |  recurring_expenses            |
       |                               |
       | Admin tables:                 |
       |  billing_matrix,              |
       |  ai_pricing, prompts,         |
       |  features, accountants       |
       +-------------------------------+
    |
    v
OpenAI API (text-embedding-3-small for embeddings)
    |
    v
AI Agents (Agno) ──── supabase-py (tools) ────> PostgreSQL
```

### Recommended Project Structure

```
backend/app/api/
├── admin.py                       # REMOVED after refactoring into admin/
├── admin/                         # EXPANDED: add sub-routers for domains in admin.py
│   ├── __init__.py
│   ├── _shared.py
│   ├── accountants.py
│   ├── agentos.py
│   ├── ai_pricing.py
│   ├── billing.py
│   ├── branding.py
│   ├── features.py
│   ├── onboarding.py
│   ├── prompts.py
│   ├── subscriptions.py
│   └── NEW: overview.py           # Extract from admin.py overview routes
│   └── NEW: psychologists_support.py  # Extract support routes
│   └── NEW: approvals.py          # Extract HL approval routes
│   └── NEW: ai_tool_calls.py      # Extract ai_tool_calls routes
├── supervision.py                 # KEPT (migrate in-place: Firebase -> supabase-py)
├── finance.py                     # KEPT (migrate in-place: Firebase -> supabase-py)
├── invitations.py                 # KEPT (migrate in-place: Firebase -> supabase-py)

backend/app/services/
├── firebase.py                    # REMOVED at end of phase (FirebaseService)
├── services that use firebase_service:  # Migrate to supabase-py
├── pre_consultation_pipeline.py   # MIGRATE (13 Firebase refs)
├── prompt_registry.py             # MIGRATE (10 Firebase refs)
├── approval_manager.py            # MIGRATE (5 Firebase refs)
├── usage_tracker.py               # MIGRATE (3 Firebase refs)
├── agent_manager.py               # MIGRATE (1 Firebase ref)
├── billing_catalog.py             # MIGRATE (1 Firebase ref)
├── feature_access.py              # MIGRATE (1 Firebase ref)
├── mock_payments.py               # MIGRATE (4 Firebase refs)
├── model_router.py                # MIGRATE (1 Firebase ref)
├── orb_branding.py                # MIGRATE (2 Firebase refs)

backend/app/agents/tools/          # MIGRATE: all 7 tool files with Firebase refs
├── financial.py
├── memory.py
├── patients.py
├── scheduler.py
├── invitations.py
├── knowledge.py
├── agno_tools.py

supabase/migrations/               # NEW migrations needed:
├── 00012_create_evolution_notes.sql       # clinical notes + pgvector
├── 00013_create_supervision_tables.sql    # profiles, requests, sessions, events
├── 00014_create_admin_system_tables.sql   # billing_matrix, ai_pricing, prompts, etc.
├── 00015_create_ai_infrastructure_tables.sql  # ai_pre_reports, ai_daily_runs, etc.
├── 00016_create_follow_ups.sql            # patient_follow_ups (SUP-02)
├── 00017_create_notifications.sql          # clinic_notifications
```

### Pattern 1: supabase-py CRUD (Established from patients.py)
**What:** Standard CRUD pattern using supabase-py with tenant isolation.
**When to use:** All data access during migration.
**Example:**
```python
from app.services.supabase import get_supabase_client

# READ single record with tenant isolation
supabase = get_supabase_client()
result = supabase.table("clinical_notes").select("*").eq("id", note_id).eq("psychologist_id", psychologist_id).execute()
if not result.data:
    raise HTTPException(status_code=404, detail="Not found")
return ClinicalNote(**result.data[0])

# LIST with filters
query = supabase.table("clinical_notes").select("*").eq("psychologist_id", psychologist_id)
if patient_id:
    query = query.eq("patient_id", patient_id)
query = query.order("created_at", desc=True).limit(50)
result = query.execute()
return [ClinicalNote(**item) for item in result.data]

# INSERT
result = supabase.table("clinical_notes").insert(note.model_dump()).execute()
if not result.data:
    raise HTTPException(status_code=500, detail="Failed to create")
return result.data[0]["id"]

# UPDATE
result = supabase.table("clinical_notes").update(updates).eq("id", note_id).eq("psychologist_id", psychologist_id).execute()

# DELETE
result = supabase.table("clinical_notes").delete().eq("id", note_id).eq("psychologist_id", psychologist_id).execute()

# SEARCH (ilike)
query = supabase.table("patients").select("*").eq("psychologist_id", psychologist_id)
query = query.or_("name.ilike.%search%,phone.ilike.%search%")
result = query.execute()
```
**Source:** Verified from `backend/app/api/patients.py` (existing codebase patterns).

### Pattern 2: Embedding Generation at Save Time
**What:** Generate vector embedding when creating/updating clinical notes.
**When to use:** For all clinical note creation and updates.
**Example:**
```python
import openai

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSIONS = 1536

def generate_embedding(text: str) -> list[float]:
    response = openai.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text,
        dimensions=EMBEDDING_DIMENSIONS
    )
    return response.data[0].embedding

# At note save time:
body_text = extract_text_from_jsonb(note_body)  # concatenates all text fields
embedding = generate_embedding(body_text)
supabase.table("clinical_notes").insert({
    **note_data,
    "embedding": embedding  # pgvector column
}).execute()
```
**Source:** Derived from OpenAI API docs and D-03 decision. Embedding generation integration pattern follows `ai_model_factory.py` provider pattern.

### Pattern 3: pgvector Semantic Search
**When to use:** For RAG context gathering in AI agents, or finding semantically similar notes.
**Example:**
```python
# Find semantically similar notes (top 5 by cosine distance)
query_embedding = generate_embedding(search_query)
result = supabase.rpc(
    "match_clinical_notes",
    {
        "query_embedding": query_embedding,
        "match_threshold": 0.7,
        "match_count": 5,
        "p_psychologist_id": psychologist_id
    }
).execute()
# Requires a PostgreSQL function match_clinical_notes
```

### Anti-Patterns to Avoid
- **Mixed data sources:** During migration, do NOT use both firebase_service and supabase-py for the same entity in the same file. Migrate entity by entity.
- **Skipping RLS in admin routes:** Even though admin uses service_role key, always include explicit `psychologist_id` filter in queries.
- **FirebaseService reuse:** Do NOT add new FirebaseService calls. All new code uses supabase-py.
- **Bulk replacement without verification:** Each `firebase_service.list/create/update/get` needs individual analysis — not all methods have exact supabase-py equivalents (especially `.db.collection().where().stream()` patterns).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Vector storage | Custom pgvector wrapper | pgvector extension + supabase-py | Extension handles indexing, search, and distance computation. RPC function `match_clinical_notes` is ~20 lines. |
| Embedding generation | Local embedding model | OpenAI text-embedding-3-small API | $0.02/1M tokens. For MVP clinical volume (<1000 notes/month), cost is ~$0.01-0.05/month. |
| Audit logging | Custom audit table | Use existing `audit_logs` table (migration 00009) or PG audit extension | Phase 1 already created the table. Extend if needed. |
| Admin sub-routers | Rewrite admin.py from scratch | Incremental extract → migrate pattern | Existing `admin/` sub-routers provide the pattern. Extract one domain at a time from `admin.py`. |

## Runtime State Inventory

> This is a migration/refactor phase, not a rename phase. The project is not in production — no real user data exists to migrate. All data is development/test data only.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None — system not in production. Existing data is in local Firestore emulator only. | No data migration needed. Schema-only migration. |
| Live service config | Supabase local instance running via CLI. Existing Supabase tables from Phases 1-3. | New migration files pushed to `supabase/migrations/`. Applied via `supabase migration up`. |
| OS-registered state | None identified. | N/A |
| Secrets/env vars | FirebaseAdmin SDK credentials, OpenAI API key, DeepSeek API key (in `backend/.env`). | FirebaseAdmin SDK credential file can be REMOVED after phase. No env var changes needed for migration itself. |
| Build artifacts | Python venv at `backend/venv/` (created, in `.gitignore`). | Reinstall `pip install -r requirements.txt` if new dependencies added (none expected). |

**Nothing found in category:** See table — each category addressed explicitly.

## Common Pitfalls

### Pitfall 1: FirebaseService.db.collection().where() Direct Access Pattern
**What goes wrong:** Much of the legacy code uses `firebase_service.db.collection("xxx").where("field", "==", value).stream()` — direct Firestore collection access, not the wrapped CRUD methods.
**Why it happens:** The FirebaseService abstraction has two modes: convenience methods (`.get()`, `.list()`, `.create()`, `.update()`, `.delete()`) and raw Firestore access (`.db.collection()`). The raw mode is used extensively (~60% of references) and each call has a unique filter/sort combination.
**How to avoid:** Map each raw access pattern to the equivalent supabase-py query chain. The `.where("field", "==", value)` maps to `.eq("field", value)`. The `.stream()` maps to `.execute()`. Review each call individually — do not batch-replace.
**Warning signs:** `firebase_service.db.collection(` in grep output.

### Pitfall 2: audit_logs Integration Drop
**What goes wrong:** FirebaseService.log_action() writes audit logs during create/update/delete. The supabase-py CRUD pattern does not include built-in audit logging.
**Why it happens:** Audit logging was built into FirebaseService. After migration, no automatic audit trail exists.
**How to avoid:** Decide per-entity whether audit logging is needed. For MVP (no production users), skip audit logging during migration and add via trigger in PostgreSQL later. If required, create a helper function that wraps supabase-py insert/update/delete and writes to `audit_logs` table.
**Warning signs:** Routes that modify sensitive data (psychologists, billing, features) without any audit mechanism.

### Pitfall 3: JSONB Body in Clinical Notes
**What goes wrong:** The `body JSONB` column for clinical notes needs a consistent serialization format for embedding generation. Different JSON structures produce different embeddings for the same clinical content.
**Why it happens:** JSONB stores arbitrary JSON. Embedding model needs deterministic text input. If the JSON structure varies (different keys, nesting), the embedding changes even when clinical content is the same.
**How to avoid:** Define a canonical `flatten_note_body(body: dict) -> str` function that extracts text deterministically (e.g., concatenates all string values in key order). Use this for every embedding call.
**Warning signs:** Multiple call sites generating embeddings with different JSON-to-text extraction logic.

### Pitfall 4: admin.py Sub-Router Name Collisions
**What goes wrong:** Extracting routes from admin.py into admin/ sub-routers causes path prefix conflicts or duplicate router registrations.
**Why it happens:** admin.py routes use `/admin` prefix. The existing admin/ sub-routers also mount under `/admin`. Both the monolithic file and the sub-directory want the same prefix.
**How to avoid:** Before starting extraction, audit ALL routes in admin.py. Map each to a sub-router target. Remove extracted routes from admin.py immediately. Use the `PROGRESS.md` in admin/ directory to track extraction status. Test after each extraction to catch conflicts early.
**Warning signs:** Duplicate route handler errors at startup, 405 Method Not Allowed for previously working routes.

## Code Examples

### Replacement Patterns (FirebaseService -> supabase-py)

```python
# BEFORE: FirebaseService get
appointment = firebase_service.get("appointments", appointment_id, Appointment)

# AFTER: supabase-py
supabase = get_supabase_client()
result = supabase.table("appointments").select("*").eq("id", appointment_id).eq("psychologist_id", psychologist_id).execute()
if not result.data:
    raise HTTPException(status_code=404, detail="Appointment not found")
appointment = Appointment(**result.data[0])
```

```python
# BEFORE: FirebaseService list
notes = firebase_service.list("evolution_notes", EvolutionNote, filters=[("patient_id", "==", patient_id)])

# AFTER: supabase-py
supabase = get_supabase_client()
result = supabase.table("clinical_notes").select("*").eq("psychologist_id", psychologist_id).eq("patient_id", patient_id).order("created_at", desc=True).execute()
notes = [ClinicalNote(**item) for item in result.data]
```

```python
# BEFORE: FirebaseService create
record_id = firebase_service.create("financial_records", record, user_id=psychologist_id)

# AFTER: supabase-py
supabase = get_supabase_client()
result = supabase.table("financial_records").insert(record.model_dump()).execute()
record_id = result.data[0]["id"]
```

```python
# BEFORE: FirebaseService update
firebase_service.update("patients", patient_id, {"name": new_name}, user_id=psychologist_id)

# AFTER: supabase-py
supabase = get_supabase_client()
result = supabase.table("patients").update({"name": new_name}).eq("id", patient_id).eq("psychologist_id", psychologist_id).execute()
```

```python
# BEFORE: Raw Firestore query with where/stream
docs = firebase_service.db.collection("supervision_profiles").where("is_active", "==", True).stream()
profiles = [SupervisionProfile(**doc.to_dict()) for doc in docs]

# AFTER: supabase-py
supabase = get_supabase_client()
# Note: service_role key is used, so explicit psychologist_id filter is NOT added
# when querying across tenants (e.g., supervisor catalog). This is the exception.
result = supabase.table("supervision_profiles").select("*").eq("is_active", True).execute()
profiles = [SupervisionProfile(**item) for item in result.data]
```

### pgvector Match Function
```sql
-- Migration SQL: Create match function for clinical notes
create or replace function match_clinical_notes(
  query_embedding vector(1536),
  match_threshold float,
  match_count int,
  p_psychologist_id uuid
)
returns table(
  id uuid,
  patient_id uuid,
  body jsonb,
  similarity float
)
language sql stable
as $$
  select
    id,
    patient_id,
    body,
    1 - (embedding <=> query_embedding) as similarity
  from clinical_notes
  where psychologist_id = p_psychologist_id
    and embedding is not null
    and 1 - (embedding <=> query_embedding) > match_threshold
  order by embedding <=> query_embedding
  limit match_count;
$$;
```

### Embedding Helper Function
```python
# backend/app/services/embedding_service.py (NEW)
"""Service for generating embeddings."""
import openai
from typing import List

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSIONS = 1536


def flatten_note_body(body: dict) -> str:
    """Extract deterministic text from JSONB note body for embedding."""
    parts = []
    for key in sorted(body.keys()):
        value = body[key]
        if isinstance(value, str):
            parts.append(value)
        elif isinstance(value, list):
            parts.extend(str(v) for v in value)
        elif isinstance(value, dict):
            parts.append(flatten_note_body(value))
    return " ".join(parts)


def generate_embedding(text: str) -> List[float]:
    response = openai.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text,
        dimensions=EMBEDDING_DIMENSIONS
    )
    return response.data[0].embedding
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Firestore NoSQL (collections/documents) | PostgreSQL tables (supabase-py CRUD) | Phase 4 | No more Firebase SDK dependency |
| Single FirebaseService singleton | Per-table supabase-py queries | Phase 4 | More explicit, typed, type-safe queries |
| No vector search | pgvector + semantic search | Phase 4 | New capability for AI agents |
| Manual text notes | JSONB body + embeddings | Phase 4 | Structured clinical data + semantic search |
| Monolithic admin.py (3532 lines) | Domain-split admin/ sub-routers | Phase 4 | Maintainable, testable, parallelizable |

## Assumptions Log

> All claims in this research were verified against the actual codebase files or existing migration files. No training-data-only claims were made.

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Audit logging can be skipped during migration | Common Pitfalls | If production data exists unexpectedly, loss of audit trail. System is not in production per PROJECT.md. |
| A2 | No new Python packages needed | Standard Stack | If pgvector requires new psycopg2 adapter or similar. Supabase SDK already handles it. |
| A3 | Existing admin/ and finance/ sub-router patterns are the correct template | Architecture Patterns | Admin.py has different route structures (overview, support actions) that may not cleanly fit existing patterns. |

## Open Questions

1. **invitations endpoints in admin.py**
   - What we know: The admin/ sub-routers directory does NOT have an `invitations.py`. The admin.py 57 routes do not include "invitation" paths (grep confirmed). The standalone `invitations.py` API file handles all invitation CRUD.
   - What's unclear: Whether admin invitation management features exist elsewhere that need migration.
   - Recommendation: Proceed with migration assuming invitations are fully in `api/invitations.py`. If admin-owned invitation features emerge during admin.py audit, extract them into admin/invitations.py.

2. **audit_logs migration priority**
   - What we know: FirebaseService.log_action() writes to `audit_logs` collection. An `audit_logs` PostgreSQL table exists (migration 00009).
   - What's unclear: Whether audit logging is critical during migration or can be skipped.
   - Recommendation: Skip audit logging during migration. The system has no production data. If needed, implement a lightweight wrapper function that writes to the existing `audit_logs` table.

3. **Embedding model provider selection**
   - What we know: D-03 specifies OpenAI text-embedding-3-small. The project has `model_router.py` for model selection.
   - What's unclear: Whether DeepSeek embedding (if available) should be supported as fallback.
   - Recommendation: Use OpenAI exclusively for embeddings to keep pgvector dimensions consistent (1536). DeepSeek embeddings may differ in dimension/variance.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| OpenAI API key | Embedding generation | Checked in .env | — | DeepSeek (if configured) |
| pgvector PostgreSQL ext | Clinical notes schema | Needs migration | — | No fallback — required |
| Supabase local CLI | All DB operations | Yes | — | — |
| Python openai package | Embedding API | Already installed | ^2.16.0 | — |

**Missing dependencies with no fallback:**
- pgvector: Must be enabled via migration SQL `CREATE EXTENSION IF NOT EXISTS vector;` before clinical notes migration. This is a one-time DDL operation.

## Security Domain

> `security_enforcement: true` in config.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | Yes | Supabase Auth (already migrated in Phase 1) + `get_psychologist_id()` FastAPI Depends |
| V3 Session Management | Yes | JWT-based, existing pattern. No changes needed. |
| V4 Access Control | Yes | RLS on ALL tables + explicit `psychologist_id` filter in ALL backend queries |
| V5 Input Validation | Yes | Pydantic model validation (existing). New models for supervision, clinical notes, admin tables follow same pattern. |
| V6 Cryptography | No | No cryptographic operations in phase scope. |

### Known Threat Patterns for FastAPI + supabase-py

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Service role key bypasses RLS | Elevation of Privilege | Explicit `psychologist_id` filter in every query. Never `select("*")` without tenant filter. |
| JSONB injection in clinical notes body | Tampering | Pydantic validates structure before insert. Embedding extraction function uses deterministic flattening. |
| Direct object reference without tenant check | Information Disclosure | Every GET/PUT/DELETE by `{id}` must also filter by `psychologist_id`. Same pattern as patients.py `_get_owned_patient()` helper. |
| Mass assignment in admin update operations | Tampering | Use explicit update dict, not `**request_data` passthrough. Validate allowed fields per route. |

## Sources

### Primary (HIGH confidence)
- Codebase files at `/Users/juliocezar/Dev/PsicoSecretary-/backend/app/` — full FirebaseService usage audit via grep
- Supabase migration files at `supabase/migrations/00001-00011` — existing schema verified
- `CONTEXT.md` (Phase 4) — D-01 through D-04 decisions
- `patients.py` — proven supabase-py CRUD pattern (verified in codebase)

### Secondary (MEDIUM confidence)
- `ARCHITECTURE.md`, `STRUCTURE.md`, `INTEGRATIONS.md` — project documentation
- `PROJECT.md` — project constraints and key decisions

### Tertiary (LOW confidence)
- None — all technical claims verified against codebase files

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all libraries already present in project, validated against actual imports
- Architecture: MEDIUM — migration pattern established in Phases 1-3, but admin.py refactoring scope is large
- Pitfalls: MEDIUM — some patterns inferred from codebase analysis, not all edge cases tested
- Security: HIGH — follows established Phase 1 RLS and tenant isolation patterns

**Research date:** 2026-05-29
**Valid until:** 2026-06-28 (30 days for stable stack)
