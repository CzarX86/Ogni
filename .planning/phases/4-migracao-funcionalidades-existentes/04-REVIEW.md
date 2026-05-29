---
phase: 4-migracao-funcionalidades-existentes
reviewed: 2026-05-29T20:00:00Z
depth: standard
files_reviewed: 105
files_reviewed_list:
  - backend/app/agents/agno_tools.py
  - backend/app/agents/secretary.py
  - backend/app/agents/tools/financial.py
  - backend/app/agents/tools/invitations.py
  - backend/app/agents/tools/knowledge.py
  - backend/app/agents/tools/memory.py
  - backend/app/agents/tools/patients.py
  - backend/app/agents/tools/scheduler.py
  - backend/app/api/accountants_public.py
  - backend/app/api/admin.py
  - backend/app/api/admin/__init__.py
  - backend/app/api/admin/_shared.py
  - backend/app/api/admin/accountants.py
  - backend/app/api/admin/agentos.py
  - backend/app/api/admin/ai_pricing.py
  - backend/app/api/admin/ai_tool_calls.py
  - backend/app/api/admin/approvals.py
  - backend/app/api/admin/billing.py
  - backend/app/api/admin/features.py
  - backend/app/api/admin/onboarding.py
  - backend/app/api/admin/overview.py
  - backend/app/api/admin/prompts.py
  - backend/app/api/admin/psychologists_support.py
  - backend/app/api/admin/subscriptions.py
  - backend/app/api/ai.py
  - backend/app/api/auth_public.py
  - backend/app/api/chat.py
  - backend/app/api/chat/main.py
  - backend/app/api/chat/onboarding.py
  - backend/app/api/clinical_ai.py
  - backend/app/api/feedback.py
  - backend/app/api/finance.py
  - backend/app/api/finance/accountant.py
  - backend/app/api/finance/mock.py
  - backend/app/api/finance/records.py
  - backend/app/api/finance/recurring.py
  - backend/app/api/invitations.py
  - backend/app/api/patient.py
  - backend/app/api/patients.py
  - backend/app/api/psychologists.py
  - backend/app/api/supervision.py
  - backend/app/api/usage.py
  - backend/app/api/whatsapp.py
  - backend/app/main.py
  - backend/app/models/schemas.py
  - backend/app/services/__init__.py
  - backend/app/services/agent_manager.py
  - backend/app/services/approval_manager.py
  - backend/app/services/auth.py
  - backend/app/services/billing_catalog.py
  - backend/app/services/clinical_ai.py
  - backend/app/services/embedding_service.py
  - backend/app/services/evolution_ai.py
  - backend/app/services/feature_access.py
  - backend/app/services/firebase.py
  - backend/app/services/health_check.py
  - backend/app/services/mock_payments.py
  - backend/app/services/model_router.py
  - backend/app/services/orb_branding.py
  - backend/app/services/pre_consultation_pipeline.py
  - backend/app/services/prompt_registry.py
  - backend/app/services/rate_limiter.py
  - backend/app/services/usage_tracker.py
  - backend/app/services/whatsapp_dispatcher.py
  - backend/requirements.txt
  - backend/scripts/manage_accountant_claims.py
  - backend/test_firebase.py
  - backend/tests/test_patients_supabase.py
  - CLAUDE.md
  - frontend/index.html
  - frontend/pnpm-workspace.yaml
  - frontend/src/components/assistant/AIAuthorizationModal.vue
  - frontend/src/components/integrations/WhatsappSettings.vue
  - frontend/src/components/layout/Navbar.vue
  - frontend/src/components/supervision/RequestsBoard.vue
  - frontend/src/composables/useRecords.ts
  - frontend/src/docs/agenda.md
  - frontend/src/docs/ai-secretary.md
  - frontend/src/docs/finance.md
  - frontend/src/docs/overview.md
  - frontend/src/docs/patients.md
  - frontend/src/docs/records.md
  - frontend/src/docs/whatsapp.md
  - frontend/src/views/AccountantAffiliateLanding.vue
  - frontend/src/views/Docs.vue
  - frontend/src/views/Finance.vue
  - frontend/src/views/Login.vue
  - frontend/src/views/Onboarding.vue
  - frontend/src/views/PatientInvitation.vue
  - frontend/src/views/PatientStatement.vue
  - frontend/src/views/Records.vue
  - frontend/src/views/Settings.vue
  - frontend/src/views/Subscription.vue
  - frontend/src/views/SupervisionHub.vue
  - frontend/vite.config.ts
  - supabase/migrations/00012_create_clinical_notes.sql
  - supabase/migrations/00013_create_supervision_tables.sql
  - supabase/migrations/00014_create_admin_system_tables.sql
  - supabase/migrations/00015_create_ai_infrastructure_tables.sql
  - supabase/migrations/00016_create_patient_follow_ups.sql
  - supabase/migrations/00017_create_notifications.sql
  - supabase/migrations/00018_create_notification_subscriptions.sql
  - supabase/migrations/00019_create_agent_feedback_tables.sql
  - supabase/migrations/00020_create_firebase_cleanup_tables.sql
findings:
  critical: 17
  warning: 8
  info: 6
  total: 31
status: issues_found
---

# Phase 4: Code Review Report

**Reviewed:** 2026-05-29T20:00:00Z
**Depth:** standard
**Files Reviewed:** 105
**Status:** issues_found

## Summary

This review covers 105 files across the Phase 4 migration from Firebase to Supabase. The migration is largely complete, but several critical issues were identified: RLS policies that grant unrestricted access to multi-tenant data (9 tables with `using (true)` on operations), a Firebase import that breaks `whatsapp_dispatcher.py` at import time, scheduler logic nesting that prevents reminders from registering, a cross-tenant data leak in the Agno agent patient tool, and Pydantic v2 compatibility issues. Additionally, the rate limiter is in-memory only (lost on restart), the OTP salt falls back to the Evolution API key, and several cross-tenant tables have no tenant isolation at the RLS level.

---

## Critical Issues

### CR-01: whatsapp_dispatcher.py cannot be imported because firebase.py raises at module level

**File:** `backend/app/services/whatsapp_dispatcher.py:12`
**Issue:** Line 12 does `from app.services.firebase import get_firestore_client as get_firebase_firestore_client`. The `firebase.py` module has `raise ImportError(...)` at the top level (line 3). Python executes this on module import, causing `whatsapp_dispatcher.py` to fail at import time. No WhatsApp message dispatching works.

Additionally, `_notify_dispatch_deadline` (line 133-135) accesses `self._firestore` which calls the property getter that also imports this dead module.

**Fix:** Remove the Firebase import entirely. The `_notify_dispatch_deadline` method should write to Supabase's `clinic_notifications` table instead of Firestore. Remove the `_firestore` property (lines 71-79) and all usage of `self._firestore`.

### CR-02: RLS `using (true)` on accountant_assignments UPDATE and DELETE (00020 migration)

**File:** `supabase/migrations/00020_create_firebase_cleanup_tables.sql:203-210`
**Issue:** Two RLS policies on `accountant_assignments` use `using (true)` without any tenant check:
```sql
create policy "Users can update own accountant assignments"
  on public.accountant_assignments for update
  using (true) with check (true);
create policy "Users can delete own accountant assignments"
  on public.accountant_assignments for delete
  using (true);
```
Any authenticated user can update or delete any accountant assignment record belonging to any psychologist.

**Fix:** Replace `using (true)` with `using (psychologist_id = auth.uid())` and `with check (psychologist_id = auth.uid())` for both policies.

### CR-03: RLS `using (true)` on onboarding_faq for ALL operations (00014 migration)

**File:** `supabase/migrations/00014_create_admin_system_tables.sql:299-313`
**Issue:** The `onboarding_faq` table has `using (true)` on all DML operations. Any authenticated user can read, modify, or delete any onboarding FAQ record. This table lacks `psychologist_id` entirely in 00014.

Note: Migration 00020 creates a *different* `onboarding_faq` table with per-psychologist RLS. Having two competing definitions of the same table name across migrations means the second one (00020) will fail on `CREATE TABLE` since the table already exists.

**Fix:** Consolidate into a single `onboarding_faq` table definition. Use `psychologist_id = auth.uid()` for tenant isolation.

### CR-04: RLS `using (true)` on billing_matrix for ALL operations (00014 migration)

**File:** `supabase/migrations/00014_create_admin_system_tables.sql:35-50`
**Issue:** `billing_matrix` table has `using (true)` on select, insert, update, and delete. Any authenticated user can read or modify billing matrix data (plan pricing, configuration). This is a cross-tenant data leak for pricing information.

**Fix:** Restrict to service_role only (remove public RLS policies) or create a specific admin role check.

### CR-05: RLS `using (true)` on accountant_profiles for ALL operations (00014 and 00020)

**File:** `supabase/migrations/00014_create_admin_system_tables.sql:378-393`
**File:** `supabase/migrations/00020_create_firebase_cleanup_tables.sql:250-261`
**Issue:** Both migrations create `accountant_profiles` tables with `using (true)` on all four operations. Any authenticated user can modify accountant profiles. Note: two different table definitions for `accountant_profiles` across migrations — the second will fail with "relation already exists".

**Fix:** Consolidate into one table. Restrict write operations to service_role or admin-only.

### CR-06: RLS `using (true)` on accountant_leads for ALL operations (00014 migration)

**File:** `supabase/migrations/00014_create_admin_system_tables.sql:416-428`
**Issue:** `accountant_leads` allows any authenticated user to insert, update, delete, and select any lead.

**Fix:** Restrict to service_role only (these are public-facing lead forms that should use anon key, but modifications should be controlled).

### CR-07: RLS `using (true)` on ai_pricing for ALL operations (00014 migration)

**File:** `supabase/migrations/00014_create_admin_system_tables.sql:76-89`
**Issue:** `ai_pricing` table with pricing data is world-writable by any authenticated user. A malicious user could set AI pricing to zero (or astronomical values) affecting cost calculations across all tenants.

**Fix:** Restrict writes to service_role only. Reads can remain public if needed for cost calculation.

### CR-08: RLS `using (true)` on prompt_definitions, prompt_overrides, prompt_model_overrides (00014 migration)

**File:** `supabase/migrations/00014_create_admin_system_tables.sql:116-131, 148-163, 180-195`
**Issue:** All prompt-related tables allow any authenticated user to read and modify prompts. This is a critical security issue — prompt definitions can be read by any user (leaking system prompts) and modified (enabling prompt injection attacks on other tenants' AI agents).

**Fix:** Restrict all operations to service_role only.

### CR-09: RLS `using (true)` on feature_grants INSERT and DELETE (00014 migration)

**File:** `supabase/migrations/00014_create_admin_system_tables.sql:224-235`
**Issue:** Feature grant insert policy uses `with check (true)` and delete uses `using (true)`. Any authenticated user can create or delete feature grants for any psychologist, bypassing subscription-based feature access control.

**Fix:** Restrict insert and delete to service_role only.

### CR-10: Reminder scheduler only registers when retry scheduler is disabled

**File:** `backend/app/main.py:287-289`
**Issue:** The WhatsApp reminder scheduler job is nested inside the `else` block of the retry scheduler config. The indentation:
```python
if retry_scheduler_enabled:
    # ...
else:
    logger.info(...)

    # Reminder job — THIS IS INSIDE THE ELSE BLOCK
    reminders_scheduler_enabled = ...
    if reminders_scheduler_enabled:
        scheduler.add_job(check_whatsapp_reminders, ...)
```
This means reminders only get scheduled when the retry scheduler is explicitly disabled. In normal operation, WhatsApp reminders never fire.

**Fix:** Move the reminder scheduler registration outside the `if/else` block, making it independent.

### CR-11: Missing tenant isolation in Agent `_get_patient_details_tool`

**File:** `backend/app/agents/agno_tools.py:206-210`
**Issue:** The `get_patient_details` tool queries patients by ID without filtering by `psychologist_id` (tenant_id):
```python
result = self.supabase.table("patients").select("*").eq("id", patient_id).execute()
```
An agent from psychologist A can look up patient details belonging to psychologist B, as long as they know the patient's UUID.

**Fix:** Add `.eq("psychologist_id", self.tenant_id)` to the query.

### CR-12: AUTH_OTP_SALT falls back to EVOLUTION_API_KEY

**File:** `backend/app/api/auth_public.py:72-78`
**Issue:** When `AUTH_OTP_SALT` is not configured, the OTP code hash falls back to `EVOLUTION_API_KEY`:
```python
salt = os.getenv("AUTH_OTP_SALT", "")
if not salt:
    salt = os.getenv("EVOLUTION_API_KEY", "fallback-auth-salt")
```
This couples two independent security mechanisms. If the Evolution API key is compromised, OTP verification hashes are also compromised. Additionally, if both are missing, it uses a hardcoded `"fallback-auth-salt"` string as the HMAC salt.

**Fix:** Remove the Evolution API key fallback. Require `AUTH_OTP_SALT` to be explicitly configured in production. Use `AUTH_OTP_SALT_STRICT` (already defined) to enforce this.

### CR-13: Hardcoded owner emails with no verification mechanism

**File:** `backend/app/services/auth.py:9`
**Issue:** Owner emails are hardcoded: `OWNER_EMAILS = ["julio.cezar777@gmail.com", "admin@psicosecretary.com"]`. The `is_owner` function (line 123) checks JWT claims for email match. If a JWT token is forged or the email claim is manipulated, an attacker could gain owner-level access. Additionally, the "local-dev-user" fallback (lines 59, 63-64, 107-108) always returns owner-level email in dev bypass mode.

**Fix:** Use Supabase Auth custom claims to mark owner status. Verify email claim against a configuration source (env var or Supabase table) rather than hardcoded values. Remove the implicit owner status from dev bypass.

### CR-14: Rate limiter is in-memory only — no cross-instance persistence

**File:** `backend/app/services/rate_limiter.py:15-16`
**Issue:** Rate limiting state is stored in an in-memory dictionary with a threading lock. This is lost on server restart and does not work across multiple instances (horizontal scaling). After restart, rate limits reset, allowing an attacker to bypass per-hour limits by timing requests around restarts.

**Fix:** Implement rate limiting using PostgreSQL (Supabase) with a TTL-based cleanup, or use an external store like Redis. At minimum, document this limitation and add a startup warning.

### CR-15: Agent patient search fetches ALL patients before filtering in Python

**File:** `backend/app/agents/tools/patients.py:17-18`
**Issue:** `search_patients` fetches ALL patients for the tenant and filters in Python:
```python
result = supabase.table("patients").select("*").eq("psychologist_id", self.tenant_id).execute()
patients = [Patient(**item) for item in result.data]
matches = [{"id": p.id, ...} for p in patients if name.lower() in p.name.lower()]
```
For a psychologist with thousands of patients, this loads all records into memory and iterates twice. Additionally, this bypasses RLS because it uses the service-level Supabase client.

**Fix:** Use the Supabase `.ilike()` filter to push the search to the database: `.ilike("name", f"%{name}%")`. Same for `search_patients` in `agno_tools.py`.

### CR-16: Pydantic v2 `.dict()` calls instead of `.model_dump()`

**File:** `backend/app/api/finance.py:1885-1886`
**Issue:** Two method calls use `.dict()` (deprecated in Pydantic v2):
```python
sorted([a.dict() for a in appointments], ...)
sorted([r.dict() for r in records], ...)
```
In Pydantic v2, `.dict()` is renamed to `.model_dump()`. The `.dict()` method is deprecated and will be removed in v3. If the project pins Pydantic v1, this is fine, but everywhere else in the codebase uses `.model_dump()`.

**Fix:** Replace `a.dict()` with `a.model_dump()` and `r.dict()` with `r.model_dump()`.

### CR-17: Duplicate `onboarding_faq` and `accountant_profiles` table definitions across migrations

**File:** `supabase/migrations/00014_create_admin_system_tables.sql:278-288` and `supabase/migrations/00020_create_firebase_cleanup_tables.sql:102-113`
**File:** `supabase/migrations/00014_create_admin_system_tables.sql:357-366` and `supabase/migrations/00020_create_firebase_cleanup_tables.sql:236-243`
**Issue:** Both `onboarding_faq` and `accountant_profiles` tables are `CREATE TABLE`d in both migration 00014 and 00020, with different schemas. Migration 00020 will fail on "relation already exists" because 00014 already created these tables. The two definitions are also structurally incompatible (00014's `onboarding_faq` has `title`/`content`/`aliases text[]`/`is_archived`; 00020's has `question`/`answer`/`aliases jsonb`/`archived boolean`).

**Fix:** Consolidate into a single migration. Drop duplicate tables from one of the migrations. Use `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` in 00020 if adding new columns.

---

## Warnings

### WR-01: Custom JWT generation bypasses Supabase Auth

**File:** `backend/app/api/auth_public.py:143-157`
**Issue:** `_create_supabase_token` generates custom JWTs using `SUPABASE_JWT_SECRET` directly. This bypasses Supabase Auth's token management (refresh tokens, token revocation, session management). Any code path that generates tokens this way has no way to revoke sessions.

**Fix:** Use `supabase.auth.admin.generate_link()` or Supabase Auth API to generate tokens. If custom tokens are required, document the security trade-offs and ensure they have short TTLs.

### WR-02: Scheduler jobs registered without replace_existing

**File:** `backend/app/main.py:260-298`
**Issue:** All `scheduler.add_job()` calls use `id=` but do not set `replace_existing=True`. If the scheduler is started, stopped, and restarted (e.g., during development with `--reload`), duplicate jobs with the same ID will accumulate, causing duplicate execution.

**Fix:** Add `replace_existing=True` to all `scheduler.add_job()` calls.

### WR-03: `finance.py` double-checks all financial records in memory instead of using DB filters

**File:** `backend/app/api/finance.py:581-588`, `978-980`, `977-978`, `1668-1673`
**Issue:** Multiple endpoints fetch ALL financial records for a psychologist, then filter in Python by date range. For psychologists with thousands of records over years, this transfers large datasets and does filtering client-side. The `get_dashboard` endpoint alone (line 978) fetches all records for all time.

**Fix:** Use `.gte()` and `.lte()` filters on the Supabase query to push date filtering to the database.

### WR-04: `finance.py` uses bare `datetime.utcnow()` producing naive datetimes

**File:** `backend/app/api/finance.py:77`, `710`, `966`, `1109`, `1260`, `1668`, `1698`, etc.
**Issue:** Multiple places use `datetime.utcnow()` which returns a naive (timezone-unaware) datetime. This is compared against `_coerce_datetime` output which produces aware datetimes. Comparisons between naive and aware datetime objects raise `TypeError` in Python 3.

**Fix:** Use `datetime.now(timezone.utc)` everywhere instead of `datetime.utcnow()`.

### WR-05: `main.py` `__name__ == "__main__"` block uses reload=True in uvicorn.run

**File:** `backend/app/main.py:348`
**Issue:** `uvicorn.run("app.main:app", host="0.0.0.0", port=port, reload=True)` — Using `reload=True` in this `__main__` block is incorrect. When running with `python -m app.main`, the reload will not work correctly because `__name__` won't be `"__main__"` after reload. The reload feature should be configured via CLI args or a separate run script.

**Fix:** Remove `reload=True` from `uvicorn.run()` and document that users should run `uvicorn app.main:app --reload` for development.

### WR-06: Leading space in default patient name " Paciente"

**File:** `backend/app/api/patients.py:315`
**Issue:** `patient_names[p["id"]] = p.get("name", " Paciente")` — There's a leading space before "Paciente" in the default name fallback. This will display as " Paciente" (with leading space) in responses.

**Fix:** Change to `p.get("name") or "Paciente"`.

### WR-07: `openai.embeddings.create()` call without API key validation

**File:** `backend/app/services/embedding_service.py:51-56`
**Issue:** `generate_embedding` calls `openai.embeddings.create()` without first checking if the OpenAI API key is configured. If the API key is missing, this will raise a cryptic `openai.AuthenticationError` instead of a clear error message.

**Fix:** Add a check at the top of the function:
```python
if not os.getenv("OPENAI_API_KEY"):
    raise RuntimeError("OPENAI_API_KEY not configured for embedding generation")
```

### WR-08: `admin/__init__.py` dynamic import of legacy admin.py is fragile

**File:** `backend/app/api/admin/__init__.py:49-59`
**Issue:** The `__init__.py` uses `importlib.util.spec_from_file_location` to dynamically load the legacy `admin.py` file as `app.api.admin_legacy`. This is fragile because relative imports in `admin.py` (`from .admin._shared import ...`) depend on `__package__` being set correctly. Any change to the import mechanism could break the admin routes.

**Fix:** Move the remaining admin.py routes (WhatsApp auth-instance management) into a dedicated sub-module under `app/api/admin/` and remove the dynamic import entirely.

---

## Info

### IN-01: Unused OWNER_EMAILS normalization function

**File:** `backend/app/services/auth.py:131-132`
**Issue:** `_normalized_owner_emails()` is defined but never called outside `is_owner()` which already normalizes inline (line 128). The function duplicates logic.

**Fix:** Remove the unused function or consolidate with `is_owner()`.

### IN-02: `_get_psychologist_data` in `_shared.py` has unused `db` parameter

**File:** `backend/app/api/admin/_shared.py:154`
**Issue:** The function signature is `async def _get_psychologist_data(db, psychologist_id: str)` but `db` is never used — the function calls `get_supabase_client()` internally.

**Fix:** Remove the unused `db` parameter.

### IN-03: Comment references to Firestore in migrated code

**File:** `backend/app/api/admin/_shared.py:197`
**File:** `backend/app/api/accountants_public.py:58`
**Issue:** Comments still reference Firestore ("Build psychologist summary from Firestore doc", "persists a Firestore document under..."). These are misleading since the code now uses Supabase.

**Fix:** Update comments to reference PostgreSQL/Supabase.

### IN-04: `FEATURE_GRANTS_COLLECTION` string constant used instead of table name

**File:** `backend/app/services/feature_access.py:8`
**Issue:** `FEATURE_GRANTS_COLLECTION = "feature_grants"` — This was legacy from Firestore collection names. The constant name still says "COLLECTION" rather than "TABLE".

**Fix:** Rename to `FEATURE_GRANTS_TABLE` for clarity.

### IN-05: `_extract_json` in clinical_ai.py has redundant `raw = text.strip()` logic

**File:** `backend/app/services/clinical_ai.py:58-63`
**Issue:** Lines 58-63 strip the text and try to remove markdown code fences, then at line 68 search for JSON patterns. The code fence removal and the regex search overlap — if the text has `json` code blocks, both blocks apply. The regex at line 68 also handles the case where stripping already removed the fences.

**Fix:** Simplify to try `json.loads` first on the raw text, then try the regex as fallback.

### IN-06: Patient follow_up `list_patient_trackers` sorts after Python deserialization

**File:** `backend/app/api/patients.py:490-491`
**Issue:** Trackers are fetched from the DB, deserialized, then sorted in Python by `created_at`. The Supabase `.order("created_at", desc=True)` was already applied, so the Python sort is a no-op.

**Fix:** Remove the unnecessary Python sort.

---

_Reviewed: 2026-05-29T20:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
