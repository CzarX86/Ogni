# Plan 04-07 Summary: AI Services Migration

## Objective

Migrate 7 backend service files from Firebase/Firestore to Supabase/PostgreSQL. These are shared infrastructure services used by API routes and AI agents.

## Tasks Executed

### Task 1: prompt_registry.py, approval_manager.py, usage_tracker.py
- **prompt_registry.py** (11 firebase_service refs removed):
  - `_fetch_prompt_definitions_from_db()`: Firestore `.stream()` -> `supabase.table("prompt_definitions").select("*")`
  - `_upsert_prompt_definition_document()`: Firestore doc CRUD -> supabase select-then-upsert by prompt_id
  - `save_prompt_definition()`: Firestore doc merge -> supabase upsert by prompt_id
  - Store only PG table columns; extra metadata fields (group, kind, etc.) use in-memory defaults
  - `_get_override_from_db()`: Firestore doc get -> `supabase.table("prompt_overrides")` select by prompt_id
  - `get_prompt_model_override()`: Firestore doc get -> `supabase.table("prompt_model_overrides")` select by prompt_id
  - `save_prompt_override()`: Firestore doc set -> supabase upsert (maps `template` -> `override_template`)
  - `clear_prompt_override()`: Firestore doc delete -> supabase delete by prompt_id
  - `save_prompt_model_override()`: Firestore doc set -> supabase upsert by prompt_id
  - `clear_prompt_model_override()`: Firestore doc delete -> supabase delete by prompt_id

- **approval_manager.py** (6 firebase_service refs removed):
  - `create_approval_request()`: `firebase_service.create()` -> `supabase.table("hl_approval_tasks").insert()`
  - `decide_task()`: raw Firestore doc get -> `supabase.table("hl_approval_tasks").select("*").eq("id", task_id)` then update
  - `expire_pending_tasks()`: Firestore .where().stream() -> supabase select + filter by status

- **usage_tracker.py** (4 firebase_service refs removed):
  - `log_usage()`: Firestore doc set on "ai_usage_logs" -> `supabase.table("ai_usage_logs").insert()` with PG-compatible columns
  - `log_tool_call()`: Firestore doc set on "ai_tool_calls" -> `supabase.table("ai_tool_calls").insert()` with PG-compatible columns
  - `list_pricing_rules()`: Firestore collection stream -> `supabase.table("ai_pricing").select("*")` (maps input_price/output_price)

### Task 2: feature_access.py, orb_branding.py, agent_manager.py, model_router.py
- **feature_access.py** (2 firebase_service refs removed):
  - `resolve_feature_access()`: Firestore .where() chain -> `supabase.table("feature_grants").select("*").eq("psychologist_id", tenant_id).eq("feature_key", code)`
  - Maps `enabled` boolean to `grant_type: "allow"` or `"limit"`; `limits` jsonb for limit_value

- **orb_branding.py** (3 firebase_service refs removed):
  - `load_orb_branding_config()`: Firestore single doc read -> `supabase.table("orb_branding").select("*").order("updated_at", desc=True).limit(1)` with config jsonb
  - `save_orb_branding_config()`: Firestore update -> supabase upsert (config stored in jsonb column)

- **agent_manager.py** (2 firebase_service refs removed):
  - `set_status()`: Firestore doc set (merge) -> supabase select-then-upsert on ai_status table
  - Stores AI agent status in config jsonb column

- **model_router.py** (2 firebase_service refs removed):
  - `get_tenant_settings()`: `firebase_service.get("psychologists", ...)` -> `supabase.table("psychologists").select("*").eq("id", tenant_id)`

## Verification Results

All 7 files verified:
- 0 firebase_service references across all migrated files
- `get_supabase_client` imported and used in all 7 files
- Function signatures and return types preserved
- All existing exports in `__init__.py` remain intact

## Key Design Decisions

1. **PG table schema mismatch**: Several PG tables have fewer columns than the Firestore documents they replace (e.g., `prompt_definitions` lacks metadata columns like `group`, `kind`, `description`). Extra metadata uses in-memory defaults rather than PG storage. This is acceptable as a migration trade-off; columns can be added in a follow-up migration.

2. **Column name mapping**: `prompt_overrides.override_template` maps to the code's `template` field. `ai_pricing.input_price`/`output_price` map to the code's `input`/`output`. The code reads/writes through adapter logic.

3. **hl_approval_tasks table**: Does not yet exist in the schema. The code now writes to it via supabase-py; the table must be created as part of a migration.

## Files Modified
- `backend/app/services/prompt_registry.py` (10+ firebase_service refs replaced)
- `backend/app/services/approval_manager.py` (6 firebase_service refs replaced)
- `backend/app/services/usage_tracker.py` (4 firebase_service refs replaced)
- `backend/app/services/feature_access.py` (2 firebase_service refs replaced)
- `backend/app/services/orb_branding.py` (3 firebase_service refs replaced)
- `backend/app/services/agent_manager.py` (2 firebase_service refs replaced)
- `backend/app/services/model_router.py` (2 firebase_service refs replaced)
