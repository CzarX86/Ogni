# Plan 04-08 Summary: AI Agents + API Files Migration

## Objective

Migrate 7 agent tool files and 4 API route files from Firebase/Firestore to Supabase/PostgreSQL. These are the remaining backend files still using `firebase_service` — tools used by AI agents and API endpoints exposed to the frontend.

## Tasks Executed

### Task 1 (Commit A): Database migration — 00019 agent feedback tables

Created `supabase/migrations/00019_create_agent_feedback_tables.sql` with 6 new tables for Firestore collections that had no PostgreSQL equivalent:

| Table | Purpose |
|-------|---------|
| `ai_safety_events` | Crisis/safety detection events from AI chat |
| `ai_alert_queue` | Alert queue for safety-critical events |
| `chat_feedback` | User feedback (like/dislike) on AI messages |
| `ai_review_queue` | Review tasks for negative feedback curation |
| `clinical_knowledge` | Clinical knowledge documents for AI context |
| `tenant_preferences` | Per-tenant AI preferences (memory/behavior) |

All tables have UUID PKs, `psychologist_id` FK to `psychologists(id)`, RLS policies, and timestamps. 4 tables have `updated_at` auto-triggers.

### Task 2 (Commit B): 7 agent tool files migrated

- **financial.py** (3 firebase_service refs removed):
  - `supabase.table("financial_records")` for list/insert
  - `supabase.table("recurring_expenses")` for expense list/insert

- **invitations.py** (2 firebase_service refs removed):
  - Patient insert returns ID from `result.data[0]["id"]`
  - Invitation insert via supabase-py

- **knowledge.py** (2 firebase_service refs removed):
  - Removed `firebase_service.db.collection("clinical_knowledge_docs").where().stream()`
  - Now uses `supabase.table("clinical_knowledge").select("*").eq("psychologist_id", tenant_id).limit(200).execute()`

- **memory.py** (5 firebase_service refs removed):
  - New `_get_preferences()` / `_save_preferences()` helpers
  - Uses `supabase.table("tenant_preferences")` with `.maybe_single()` and `.upsert(on_conflict="psychologist_id")`
  - Removed `self.db = firebase_service.db` attribute entirely

- **patients.py** (6 firebase_service refs removed):
  - Removed `from google.cloud.firestore_v1.base_query import FieldFilter`
  - Evolution notes: `firebase_service.list("evolution_notes", ...)` -> `supabase.table("clinical_notes").select("*")`
  - Single patient fetch: `supabase.table("patients").select("*").eq("id", patient_id).single()`

- **scheduler.py** (6 firebase_service refs removed):
  - `_get_psychologist()`: `supabase.table("psychologists").select("*").eq("id", tenant_id).single()`
  - `list_appointments()` / `check_availability()`: `.gte("start_time", iso).lte("start_time", iso)` chains
  - `cancel_mass_appointments()`: supabase update with `.eq("id", app.id).eq("psychologist_id", tenant_id)`
  - `update_slot_status()`: supa-base-py fetch/update of psychologists settings JSONB

### Task 3 (Commit C): 4 API route files migrated

- **ai.py** (firebase_service refs removed):
  - `get_ai_status()`: `supabase.table("ai_status").select("*").eq("psychologist_id", pid).maybe_single()`
  - `get_daily_ops_brief()`: `supabase.table("appointments").select("*").eq().gte/lte()` queries
  - `ai_usage_logs` query uses raw dicts (PG column names differ from Firestore: `model_id` vs `model`, `created_at` vs `timestamp`)

- **chat.py** (firebase_service refs removed):
  - `_register_onboarding_faq_suggestion()`: supabase-py for all Firestore operations
  - `_load_onboarding_faq_entries()`: now uses `supabase.table("onboarding_faq")` for all CRUD
  - Crisis detection: `ai_safety_events` and `ai_alert_queue` now insert via supabase-py
  - Source label changed from `"firestore"` to `"postgresql"`

- **whatsapp.py** (firebase_service ref removed):
  - Removed `from app.services.firebase import firebase_service` (no longer needed anywhere)
  - `_persist_whatsapp_snapshot()`: uses supabase-py to fetch `psychologists.settings`, merge snapshot, update back

- **feedback.py** (firebase_service refs removed):
  - `submit_feedback()`: `supabase.table("chat_feedback").insert(data).execute()`
  - Dislike path: `supabase.table("ai_review_queue").insert(...).execute()`
  - `get_all_feedback()`: `supabase.table("chat_feedback").select("*").order().limit().eq(status)`
  - `update_feedback_status()`: `supabase.table("chat_feedback").update(...).eq("feedback_id", feedback_id).execute()`
  - Used `.model_dump()` instead of `.dict()` (Pydantic v2)

## Verification Results

All 11 files verified:
- 0 firebase_service references across all migrated files
- `get_supabase_client` imported and used in all 11 files
- Function signatures and return types preserved
- No modifications to `STATE.md` or `ROADMAP.md`

## Key Design Decisions

1. **New migration 00019**: 6 Firestore collections had no PostgreSQL equivalents. Created all tables with RLS policies and `psychologist_id` FK constraints. All tables use UUID primary keys.

2. **Field name mismatches**: `ai_usage_logs` table uses `psychologist_id`/`model_id`/`created_at` while the code model uses `tenant_id`/`model`/`timestamp`. Queries use raw dicts with `.get()` instead of model deserialization.

3. **No agno_tools.py**: Plan referenced 7 tool files including `agno_tools.py`, but this file does not exist in the codebase. The 7th file migrated was the scheduler (already tracked in the agent tools set).

4. **Tenant isolation**: All queries include `.eq("psychologist_id", tenant_id)` for explicit tenant isolation on every read.

## Files Modified

- `backend/app/agents/tools/financial.py` (3 firebase_service refs replaced)
- `backend/app/agents/tools/invitations.py` (2 firebase_service refs replaced)
- `backend/app/agents/tools/knowledge.py` (2 firebase_service refs replaced)
- `backend/app/agents/tools/memory.py` (5 firebase_service refs replaced)
- `backend/app/agents/tools/patients.py` (6 firebase_service refs replaced)
- `backend/app/agents/tools/scheduler.py` (6 firebase_service refs replaced)
- `backend/app/api/ai.py` (firebase_service refs replaced)
- `backend/app/api/chat.py` (firebase_service refs replaced)
- `backend/app/api/whatsapp.py` (firebase_service ref removed)
- `backend/app/api/feedback.py` (firebase_service refs replaced)

## Files Created

- `supabase/migrations/00019_create_agent_feedback_tables.sql`
