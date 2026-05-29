---
phase: 2-mvp-core-agenda-cobranca
fixed_at: 2026-05-29T16:00:00Z
review_path: /Users/juliocezar/Dev/PsicoSecretary-/.planning/phases/2-mvp-core-agenda-cobranca/02-REVIEW.md
iteration: 1
findings_in_scope: 10
fixed: 10
skipped: 0
status: all_fixed
---

# Phase 2: Code Review Fix Report

**Fixed at:** 2026-05-29T16:00:00Z
**Source review:** /Users/juliocezar/Dev/PsicoSecretary-/.planning/phases/2-mvp-core-agenda-cobranca/02-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 10
- Fixed: 10
- Skipped: 0

## Fixed Issues

### CR-01: Literal string "now()" used instead of SQL timestamp function in update queries

**Files modified:** `backend/app/api/appointments.py`, `backend/app/api/attendance.py`, `backend/app/services/pgmq_worker.py`, `backend/app/api/billing.py`
**Commit:** 96fd2566
**Applied fix:** Replaced all 4 occurrences of `"updated_at": "now()"` with `"updated_at": datetime.now(timezone.utc).isoformat()`. Added `timezone` import where missing. The supabase-py library serializes Python dicts as JSON, so the string `"now()"` was being sent as a literal instead of executing the PostgreSQL `now()` function.

### CR-02: ASAAS retry_error_callback returns None, causing TypeError in caller

**Files modified:** `backend/app/services/asaas.py`, `backend/app/api/billing.py`
**Commit:** 223dc922
**Applied fix:** Removed `retry_error_callback=lambda retry_state: None` from the `@retry` decorator on `create_payment` so that the last exception propagates naturally when retries are exhausted. Added a None guard in `billing.py` after `await asaas.create_payment(...)` that raises a 502 HTTPException if the result is falsy or missing the `"id"` key.

### WR-01: Billing package status mismatch -- package detection never succeeds

**File modified:** `backend/app/services/billing.py`
**Commit:** bf589e2a
**Applied fix:** Changed `.eq("status", "active")` to `.in_("status", ["active", "pending"])` in the `calculate_charge_for_appointment` function. Package records are created with `status = "pending"`, so filtering only for `"active"` made the package logic unreachable.

### WR-02: PGMQ worker updates financial_records without psychologist_id tenant filter

**File modified:** `backend/app/services/pgmq_worker.py`
**Commit:** f2c77666
**Applied fix:** Added extraction of `psychologist_id` from the found financial_record and added `.eq("psychologist_id", psychologist_id)` to the update query for tenant isolation. Added a comment explaining that the service_role client bypasses RLS, so explicit filtering is required.

### WR-03: Silent error swallowing when updating appointment status after record creation

**File modified:** `backend/app/api/finance.py`
**Commit:** 89dab6db
**Applied fix:** Replaced `.single().execute()` with `.execute()` (`.single()` raises on not-found, making the `if appt_result.data` guard unreachable). Changed `except Exception: pass` to `except Exception as exc: logger.error(...)` to properly log failures. Added `import logging` and `logger = logging.getLogger("psicosecretary")`.

### WR-04: Duplicate route definition -- PATCH /appointments/{appointment_id}/status

**File modified:** `backend/app/api/attendance.py`
**Commit:** 7415e8bd
**Applied fix:** Removed the duplicate `@router.patch("/{appointment_id}/status")` endpoint and the unused `StatusUpdate` model from attendance.py. The endpoint in appointments.py already imports and delegates to `update_appointment_status_internal`, making the attendance.py route shadowed.

### WR-05: Finance upsert/insert fallback masks connection errors

**File modified:** `backend/app/api/finance.py`
**Commit:** 2c65ed5d
**Applied fix:** Removed the try/except fallback pattern from the month-closure upsert. The `upsert(closure_data, on_conflict="id")` call handles both create and update correctly, so the blind `insert()` fallback was unnecessary and could mask network/connection errors.

### IN-01: Dead code -- fetchPatients function defined but never called

**File modified:** `frontend/src/components/agenda/AgendaCalendar.vue`
**Commit:** 4ab198c3
**Applied fix:** Removed the unused `fetchPatients` async function. Patient data is already fetched in `onMounted`, making this a dead code path.

### IN-02: Empty appointmentId passed to BillingSummary

**File modified:** `frontend/src/components/agenda/AgendaCalendar.vue`
**Commit:** a9e9bba1
**Applied fix:** Removed the hardcoded `appointment-id=""` prop from the `<BillingSummary>` component. The prop was receiving an empty string with no binding, making it misleading.

### IN-03: Duplicate alias for Agenda route

**File modified:** `frontend/src/router/index.ts`
**Commit:** 8ff72f0a
**Applied fix:** Changed `alias: ['/agenda', '/calendario']` to `alias: ['/calendario']`. Since the route path is already `/agenda`, including `/agenda` as an alias was redundant.

---

_Fixed: 2026-05-29T16:00:00Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
