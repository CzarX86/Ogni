---
phase: 4-migracao-funcionalidades-existentes
reviewed: 2026-05-29T22:00:00Z
depth: standard
files_reviewed: 17
files_reviewed_list:
  - backend/app/agents/agno_tools.py
  - backend/app/agents/tools/patients.py
  - backend/app/api/auth_public.py
  - backend/app/api/finance.py
  - backend/app/api/patients.py
  - backend/app/api/admin/__init__.py
  - backend/app/api/admin/_shared.py
  - backend/app/api/accountants_public.py
  - backend/app/main.py
  - backend/app/services/auth.py
  - backend/app/services/embedding_service.py
  - backend/app/services/feature_access.py
  - backend/app/services/clinical_ai.py
  - backend/app/services/rate_limiter.py
  - backend/app/services/whatsapp_dispatcher.py
  - supabase/migrations/00020_create_firebase_cleanup_tables.sql
  - supabase/migrations/00021_fix_rls_policies.sql
verification_of: 04-REVIEW.md
original_findings: 31
resolved: 29
partial: 2
regression: 0
new_findings: 2
status: issues_found
---

# Phase 4: Code Review Verification (v2)

**Reviewed:** 2026-05-29T22:00:00Z
**Depth:** standard
**Files Reviewed:** 17
**Verification of:** 04-REVIEW.md
**Status:** issues_found

## Summary

All 31 original findings from 04-REVIEW.md were classified as part of this verification pass across the 17 modified files. Of these, **29 are fully resolved**, **2 are partially resolved**, and **0 are regressions**. Additionally, **2 new findings** were discovered in files that were modified but still have the same `datetime.utcnow()` anti-pattern identified by the original WR-04 (which was fixed only in `finance.py` but remains in `accountants_public.py` and `clinical_ai.py`).

The fixes are well-executed overall. The RLS consolidation in migrations (00020 using `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` + 00021 dropping old policies) is particularly well done. The Firebase removal from `whatsapp_dispatcher.py` is clean. No fix introduced a functional regression.

---

## Original Finding Verifications

### Critical Issues

### CR-01: whatsapp_dispatcher.py Firebase import

**Status: RESOLVED**

The Firebase import (`from app.services.firebase import get_firestore_client as get_firebase_firestore_client`) has been completely removed. The `_firestore` property no longer exists. The `_notify_dispatch_deadline` method now correctly writes to the `clinic_notifications` table via Supabase. The `send_text_reliable` and `process_retry_queue` methods all use Supabase exclusively.

---

### CR-02: RLS `using (true)` on accountant_assignments UPDATE and DELETE

**Status: RESOLVED**

Migration 00020 still creates the `using (true)` policies, but migration 00021 (lines 249-259) drops them and creates corrected policies using `psychologist_id = auth.uid()` for both UPDATE and DELETE. Since migrations run in order, this is correct. The resulting state after both migrations is secure.

---

### CR-03: RLS `using (true)` on onboarding_faq for ALL operations + duplicate CREATE TABLE

**Status: RESOLVED**

The duplicate `CREATE TABLE` issue is resolved: 00020 uses `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` (lines 102-113) instead of `CREATE TABLE`, and adds `psychologist_id` for tenant isolation. Migration 00021 (lines 165-188) drops the old permissive policies from 00014 and creates proper tenant-scoped policies. The two definitions are consolidated through extension, not duplication.

---

### CR-04: RLS `using (true)` on billing_matrix for ALL operations

**Status: RESOLVED**

Migration 00021 (lines 12-37) drops all old policies and creates new ones restricted to `auth.role() = 'service_role'` for all four operations (SELECT, INSERT, UPDATE, DELETE).

---

### CR-05: RLS `using (true)` on accountant_profiles for ALL operations + duplicate CREATE TABLE

**Status: RESOLVED**

The duplicate `CREATE TABLE` issue is resolved: 00020 uses `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` (lines 246-252) to add `uid` and `display_name` columns. Migration 00021 (lines 195-218) drops the old permissive INSERT, UPDATE, DELETE policies and creates service_role-only policies. SELECT remains public for reference lookups, which is appropriate.

---

### CR-06: RLS `using (true)` on accountant_leads for ALL operations

**Status: RESOLVED**

Migration 00021 (lines 227-242) drops old SELECT, UPDATE, DELETE policies and creates service_role-only replacements. The INSERT policy from 00014 is intentionally preserved so that anon-key clients (public lead forms) can submit leads. Correct approach per the original fix suggestion.

---

### CR-07: RLS `using (true)` on ai_pricing for ALL operations

**Status: RESOLVED**

Migration 00021 (lines 39-59) drops old INSERT, UPDATE, DELETE policies and creates service_role-only versions. The SELECT policy is not dropped, keeping reads public for client-side cost calculation. Consistent with the original fix suggestion ("writes to service_role only; reads can remain public").

---

### CR-08: RLS `using (true)` on prompt_definitions, prompt_overrides, prompt_model_overrides

**Status: RESOLVED**

Migration 00021 (lines 61-140) drops all old policies on all three tables and creates new service_role-only policies for all operations (SELECT, INSERT, UPDATE, DELETE). This completely locks down prompt data from regular authenticated users.

---

### CR-09: RLS `using (true)` on feature_grants INSERT and DELETE

**Status: RESOLVED**

Migration 00021 (lines 142-157) drops old INSERT and DELETE policies and creates service_role-only versions. SELECT and UPDATE remain tenant-scoped for normal user access. Correct approach.

---

### CR-10: Reminder scheduler only registers when retry scheduler is disabled

**Status: RESOLVED**

The reminder scheduler registration in `main.py` (lines 289-298) is now outside the `if retry_scheduler_enabled:` block (lines 272-285). Both job registrations are at the same indentation level, independent of each other. Line 289 comment confirms: "Reminder job (a cada 15 minutos) -- independent of retry scheduler config".

---

### CR-11: Missing tenant isolation in Agent `_get_patient_details_tool`

**Status: RESOLVED**

`agno_tools.py` line 208 now has `.eq("psychologist_id", self.tenant_id)` in the patient details query. The `_search_patients_tool` (line 164) also correctly filters by `self.tenant_id` with `.eq("psychologist_id", self.tenant_id)`.

---

### CR-12: AUTH_OTP_SALT falls back to EVOLUTION_API_KEY

**Status: PARTIAL**

**File:** `backend/app/api/auth_public.py:76-77`

The Evolution API key fallback is successfully removed -- this is the primary security concern and it is fixed. However, the `_code_hash` function has dead code on lines 76-77:

```python
def _code_hash(phone_e164: str, code: str) -> str:
    salt = os.getenv("AUTH_OTP_SALT", "")       # line 72
    if not salt:                                 # line 73 -- AUTH_OTP_SALT is empty
        if os.getenv("AUTH_OTP_SALT_STRICT", "0") == "1":
            raise RuntimeError("...")            # line 75 -- strict mode
        salt = os.getenv("AUTH_OTP_SALT", "")    # line 76 -- re-reads env (still empty!)
        if not salt:                             # line 77 -- ALWAYS true at this point
            raise RuntimeError("...")            # line 78-81
```

On line 72, `AUTH_OTP_SALT` is already determined to be empty. On line 76, the same env var is re-read and will also be empty. The inner `if not salt:` on line 77 is **always true** when reached. This means:

- The `AUTH_OTP_SALT_STRICT` check is effectively dead code -- the RuntimeError is always raised regardless.
- The two branches (strict vs non-strict) differ only in the error message language (Portuguese vs English).
- When `AUTH_OTP_SALT` is missing, the system **always** raises a RuntimeError; there is no graceful degradation path.

**Impact:** Low. The behavior is functionally correct (no insecure fallback). The code is just unnecessarily convoluted and the strict check is dead.

**Fix:** Simplify the logic:

```python
def _code_hash(phone_e164: str, code: str) -> str:
    salt = os.getenv("AUTH_OTP_SALT")
    if not salt:
        raise RuntimeError(
            "AUTH_OTP_SALT must be configured for OTP code hashing. "
            "Set AUTH_OTP_SALT to a unique, secret string."
        )
    payload = f"{phone_e164}|{code}|{salt}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
```

Remove the `AUTH_OTP_SALT_STRICT` dead code path entirely since it provides no behavioral difference.

---

### CR-13: Hardcoded owner emails with no verification mechanism

**Status: RESOLVED**

`OWNER_EMAILS` is now configurable via the `OWNER_EMAILS_CSV` environment variable (line 13-17 in `auth.py`), falling back to the hardcoded defaults only when no env var is set. The dev bypass (line 71) now returns `dev@localhost.local` (non-owner) instead of an owner email. The `require_verified_email` check (line 98-100) adds a layer of email verification enforcement. Supabase JWT signing with `SUPABASE_JWT_SECRET` provides the security basis for trust in JWT claims.

---

### CR-14: Rate limiter is in-memory only -- no cross-instance persistence

**Status: RESOLVED**

The rate limiter remains in-memory, but this limitation is now documented with a clear WARNING comment (lines 15-20) and a startup-time `logger.warning` message (lines 21-26). The original fix request was "at minimum, document this limitation and add a startup warning", which is satisfied. The in-memory implementation itself is unchanged.

---

### CR-15: Agent patient search fetches ALL patients before filtering in Python

**Status: RESOLVED**

Both `tools/patients.py` (line 20) and `agno_tools.py` (line 165) now use `.ilike("name", f"%{name}%")` to push the search filter to the database instead of fetching all patients and filtering in Python.

---

### CR-16: Pydantic v2 `.dict()` calls instead of `.model_dump()`

**Status: RESOLVED**

`finance.py` line 1883 now uses `a.model_dump()` and `r.model_dump()` instead of the deprecated `.dict()`. The `export_accountant` endpoint at line 1678 also correctly uses `r.model_dump()`.

---

### CR-17: Duplicate `onboarding_faq` and `accountant_profiles` table definitions across migrations

**Status: RESOLVED**

Migration 00020 uses `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` for both `onboarding_faq` (lines 102-113) and `accountant_profiles` (lines 246-252) instead of `CREATE TABLE`. This avoids the "relation already exists" error. The column additions are compatible with the existing schemas from 00014.

---

### Warnings

### WR-01: Custom JWT generation bypasses Supabase Auth

**Status: RESOLVED**

The `_create_supabase_token` function in `auth_public.py` (lines 147-171) still generates custom JWTs, but now includes an extensive docstring explaining the security trade-offs: no session revocation, fixed 24-hour TTL, and the risk of `SUPABASE_JWT_SECRET` compromise. The function also properly validates that `SUPABASE_JWT_SECRET` is configured before attempting token generation.

---

### WR-02: Scheduler jobs registered without replace_existing

**Status: RESOLVED**

All three `scheduler.add_job()` calls in `main.py` now include `replace_existing=True`:
- Line 265: health check
- Line 282: WhatsApp retry queue
- Line 298: WhatsApp reminders

---

### WR-03: `finance.py` double-checks all financial records in memory instead of using DB filters

**Status: RESOLVED**

The `_build_accountant_payload` function (lines 581-584) now uses `.gte()` and `.lte()` DB-side date filtering. The `get_dashboard` function (line 977-978) fetches records with `.gte("due_date", six_months_ago.isoformat())` instead of all-time. The `export_accountant` endpoint (lines 1668-1671) also uses DB-side date filtering. While the `get_dashboard` still does some Python-side filtering for the current month (line 994), it now operates on a 6-month window instead of all records.

---

### WR-04: `finance.py` uses bare `datetime.utcnow()` producing naive datetimes

**Status: RESOLVED**

All instances of `datetime.utcnow()` in `finance.py` have been replaced with `datetime.now(timezone.utc)`. This applies to lines 77, 97, 108, 118, 708, 964, 1109, 1261, and all other locations within the file. The `_period_bounds` function also uses timezone-aware constructors.

---

### WR-05: `main.py` `__name__ == "__main__"` block uses reload=True in uvicorn.run

**Status: RESOLVED**

`main.py` line 349 no longer has `reload=True` in the `uvicorn.run()` call. The comment on line 348 correctly documents: "Use `uvicorn app.main:app --reload` for development with auto-reload."

---

### WR-06: Leading space in default patient name " Paciente"

**Status: RESOLVED**

`patients.py` line 315 now uses `p.get("name") or "Paciente"` instead of `p.get("name", " Paciente")`. The leading space is removed.

---

### WR-07: `openai.embeddings.create()` call without API key validation

**Status: RESOLVED**

`embedding_service.py` lines 52-56 now check `os.getenv("OPENAI_API_KEY")` before calling the OpenAI API, raising a clear `RuntimeError` with a descriptive message if the key is missing.

---

### WR-08: `admin/__init__.py` dynamic import of legacy admin.py is fragile

**Status: RESOLVED**

The `admin/__init__.py` now uses explicit static imports for all 13 sub-routers (lines 7-19). The dynamic import is still present (lines 48-69) for backward compatibility with the monolithic `admin.py` and is now accompanied by a detailed FIXME comment (lines 51-57) explaining the fragility and the recommended fix path.

---

### Info

### IN-01: Unused OWNER_EMAILS normalization function

**Status: RESOLVED**

`_normalized_owner_emails()` in `auth.py` (line 139) is now called by `is_owner()` (line 136), `resolve_finance_scope_for_user()` (line 238), `get_roles_for_user()` (line 173), and `resolve_tenant_id()` (line 287). The function is no longer unused.

---

### IN-02: `_get_psychologist_data` in `_shared.py` has unused `db` parameter

**Status: RESOLVED**

The `db` parameter has been removed. The function signature at `_shared.py` line 154 is now `async def _get_psychologist_data(psychologist_id: str) -> Optional[Dict]`. It calls `get_supabase_client()` internally.

---

### IN-03: Comment references to Firestore in migrated code

**Status: RESOLVED**

- `_shared.py` line 197: Now reads "Build psychologist summary from Supabase/PostgreSQL row."
- `accountants_public.py` line 58: The docstring no longer references Firestore.

---

### IN-04: `FEATURE_GRANTS_COLLECTION` string constant used instead of table name

**Status: RESOLVED**

`feature_access.py` line 8 now uses `FEATURE_GRANTS_TABLE = "feature_grants"` instead of `FEATURE_GRANTS_COLLECTION`.

---

### IN-05: `_extract_json` in clinical_ai.py has redundant `raw = text.strip()` logic

**Status: RESOLVED**

`clinical_ai.py` lines 54-82 now implements a clean fallback chain:
1. Try `json.loads` directly (line 61)
2. Try removing markdown code fences and parse (lines 66-72)
3. Regex search as last resort (lines 75-80)

This is simpler and more logical than the original overlapping code.

---

### IN-06: Patient follow_up `list_patient_trackers` sorts after Python deserialization

**Status: RESOLVED**

`patients.py` lines 486-491: The DB query uses `.order("created_at", desc=True)` and returns the result directly without a subsequent Python sort. The unnecessary Python sort has been removed.

---

## New Findings

### NF-01: `accountants_public.py` still uses naive `datetime.utcnow()`

**File:** `backend/app/api/accountants_public.py:77`
**Issue:** Line 77 uses `datetime.utcnow()` which returns a naive (timezone-unaware) datetime. This is the same anti-pattern that was fixed in `finance.py` (WR-04). While this file was modified in the fix pass, this occurrence was not addressed. Using naive datetimes risks `TypeError` when compared against timezone-aware datetimes.

**Impact:** Low in current usage (the value is stored and returned as ISO string), but inconsistent with the codebase convention now established by the WR-04 fix.

**Fix:**
```python
# Line 77 change:
- now = datetime.utcnow()
+ now = datetime.now(timezone.utc)
```

Also add `timezone` to the import on line 8:
```python
from datetime import datetime, timezone
```

---

### NF-02: `clinical_ai.py` still uses naive `datetime.utcnow()`

**File:** `backend/app/services/clinical_ai.py:171,380`
**Issue:** Two locations in `clinical_ai.py` still use `datetime.utcnow()`:
- Line 171: `datetime.utcnow().isoformat()` -- used in the AI prompt payload
- Line 380: `datetime.utcnow().strftime('%d/%m/%Y %H:%M UTC')` -- used in markdown rendering

These produce naive datetimes. While they are used primarily for display/prompt content rather than datetime arithmetic, the issue creates inconsistency with the rest of the codebase.

**Fix:**
```python
# Line 171:
- "now_utc": datetime.utcnow().isoformat()
+ "now_utc": datetime.now(timezone.utc).isoformat()

# Line 380:
- f"- Gerado em: {datetime.utcnow().strftime('%d/%m/%Y %H:%M UTC')}"
+ f"- Gerado em: {datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M UTC')}"
```

---

_Reviewed: 2026-05-29T22:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
