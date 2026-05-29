---
phase: 2-mvp-core-agenda-cobranca
reviewed: 2026-05-29T16:00:00Z
depth: standard
files_reviewed: 18
files_reviewed_list:
  - backend/app/api/appointments.py
  - backend/app/api/asaas_webhooks.py
  - backend/app/api/attendance.py
  - backend/app/api/billing.py
  - backend/app/api/finance.py
  - backend/app/main.py
  - backend/app/services/asaas.py
  - backend/app/services/billing.py
  - backend/app/services/pgmq_worker.py
  - frontend/src/components/agenda/AgendaCalendar.vue
  - frontend/src/components/agenda/AppointmentForm.vue
  - frontend/src/components/finance/BillingSummary.vue
  - frontend/src/components/finance/PaymentHistory.vue
  - frontend/src/composables/useAppointments.ts
  - frontend/src/composables/useFinance.ts
  - frontend/src/router/index.ts
  - frontend/src/views/Agenda.vue
  - frontend/src/views/PatientPayments.vue
findings:
  critical: 2
  warning: 5
  info: 3
  total: 10
status: issues_found
---

# Phase 2: Code Review Report

**Reviewed:** 2026-05-29T16:00:00Z
**Depth:** standard
**Files Reviewed:** 18
**Status:** issues_found

## Summary

Reviewed 18 files (9 backend Python, 9 frontend TypeScript/Vue) implementing the core agenda, attendance tracking, and billing features. Found 2 critical bugs, 5 warnings, and 3 info-level items.

The critical findings affect data integrity: `"now()"` is passed as a literal string instead of the SQL function, causing `updated_at` columns to be set to the text `"now()"` instead of the actual timestamp. The ASAAS retry configuration has a dangerous pattern that causes crashes when retries are exhausted. The billing module has a logic error that makes package detection always return false.

## Critical Issues

### CR-01: Literal string "now()" used instead of SQL timestamp function in update queries

**Files:**
- `backend/app/api/appointments.py:100`
- `backend/app/api/attendance.py:54`
- `backend/app/services/pgmq_worker.py:69`
- `backend/app/api/billing.py:59`

**Issue:** Four locations pass the Python string `"now()"` as the value for `updated_at` in `supabase.table(...).update(...)` calls. The supabase-py library serializes Python dicts as JSON and sends them to the PostgREST API, which treats all JSON values as literals. The value `"now()"` arrives as the literal text string `"now()"`, not as the PostgreSQL `now()` function. For `timestamptz` columns this raises a type-casting error (400). For text columns it corrupts the data by storing the literal string.

```python
# BUG: "now()" is sent as literal string, not SQL function
supabase.table("appointments").update({
    "status": "realizado",
    "updated_at": "now()",  # <-- literal string, not actual timestamp
}).execute()
```

**Fix:** Compute the current timestamp in Python and pass the ISO string, or omit `updated_at` from the update body if the column has a `DEFAULT now()` or a trigger handles it. For correctness, use Python-side datetime:

```python
from datetime import datetime, timezone
supabase.table("appointments").update({
    "status": "realizado",
    "updated_at": datetime.now(timezone.utc).isoformat(),
}).execute()
```

### CR-02: ASAAS retry_error_callback returns None, causing TypeError in caller when retries exhausted

**File:** `backend/app/services/asaas.py:149-150`

**Issue:** The `@retry` decorator on `create_payment` uses `retry_error_callback=lambda retry_state: None`, which causes the entire `create_payment` method to return `None` when all 3 retry attempts fail. The caller in `billing.py` (line 57) does `payment["id"]` immediately, which throws `TypeError: 'NoneType' object is not subscriptable`. This crashes the entire charge creation endpoint without returning an error to the user.

The tenacity `retry_error_callback` replaces the normal return value of the decorated function. When all retries are exhausted, it returns `None` instead of propagating the original exception. The docstring comment says "Last-attempt exception propagates" which is incorrect -- the callback intercepts the exception and returns `None`.

```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=2, min=2, max=10),
    retry=retry_if_exception_type(_RETRYABLE_EXCEPTIONS),
    retry_error_callback=lambda retry_state: None,  # <-- returns None, masking error
)
async def create_payment(...):
    ...

# In billing.py line 57:
payment = await asaas.create_payment(...)  # None on exhaustion
supabase.table("financial_records").update({
    "asaas_id": payment["id"],  # <-- TypeError: 'NoneType' object is not subscriptable
}).execute()
```

**Fix:** Remove the `retry_error_callback` entirely so that the last exception propagates naturally. The `HTTPException` re-raise in the inner try/except already handles 4xx errors cleanly. If a different fallback value is desired, return a structured dict with an error key:

```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=2, min=2, max=10),
    retry=retry_if_exception_type(_RETRYABLE_EXCEPTIONS),
)
async def create_payment(self, ...):
    # (rest unchanged)
```

Also add a None guard in the caller (`billing.py` line 55-57):

```python
payment = await asaas.create_payment(...)
if not payment or "id" not in payment:
    raise HTTPException(status_code=502, detail="ASAAS payment creation failed after retries")
```

## Warnings

### WR-01: Billing package status mismatch -- package detection never succeeds

**File:** `backend/app/services/billing.py:73-74`

**Issue:** The `calculate_charge_for_appointment` function queries `financial_records` with `.eq("status", "active")` to detect active monthly packages. However, the function itself creates package records in lines 115-124 with `"status": "pending"`. No code path in the reviewed files creates records with `status = "active"`. This means `has_active_package` is always `False`, and the package logic (lines 84-108) is dead code -- every session is charged at full rate regardless of active packages.

```python
package_result = (
    supabase.table("financial_records")
    .select("*")
    .eq("type", "package")
    .eq("status", "active")  # <-- "active" but records are created as "pending"
    ...
)
```

**Fix:** Use the correct status value. If the intended status after manual confirmation is "active", check for that status. If "pending" means the package is pending activation, the query should use `.in_("status", ["active", "pending"])` or a dedicated `is_active` column on the financial_records table.

### WR-02: PGMQ worker updates financial_records without psychologist_id tenant filter

**File:** `backend/app/services/pgmq_worker.py:52-57`

**Issue:** The `process_asaas_event` function queries `financial_records` using only `.eq("asaas_id", payment_id)` without also filtering by `psychologist_id`. The service uses a `get_supabase_client()` call (likely with `service_role` key) that bypasses Row-Level Security. While ASAAS payment IDs are unique UUIDs making cross-tenant collisions extremely unlikely, this violates the project's explicit tenant isolation policy ("All queries MUST include psychologist_id filter for tenant isolation since the service_role supabase client bypasses RLS").

```python
record = (
    supabase.table("financial_records")
    .select("*")
    .eq("asaas_id", payment_id)
    # Missing: .eq("psychologist_id", <something>)
    .execute()
)
```

**Fix:** Join with the ASAAS webhook payload to extract the psychologist_id, or include a psychologist_id check in the query. The ASAAS webhook response includes payment metadata that could identify the psychologist. Alternatively, add psychologist_id to the `asaas_id` join query:

```python
# After finding the financial_record, verify it belongs to the correct tenant
record = supabase.table("financial_records").select("*").eq("asaas_id", payment_id).execute()
if record.data:
    psychologist_id = record.data[0].get("psychologist_id")
    # ...use psychologist_id in subsequent queries
```

### WR-03: Silent error swallowing when updating appointment status after record creation

**File:** `backend/app/api/finance.py:1137`

**Issue:** The `create_record` endpoint contains a bare `except Exception: pass` block that silently swallows all errors when trying to mark an appointment as paid. This masks real failures such as network errors, schema mismatches, or authentication issues. The `.single()` supabase-py call itself raises exceptions when no row is found, meaning the `if appt_result.data` guard after it is unreachable on the not-found path.

```python
try:
    appt_result = supabase.table("appointments").select("*")...single().execute()
    if appt_result.data:  # <-- unreachable when .single() raises on not-found
        supabase.table("appointments").update({...}).execute()
except Exception:
    pass  # <-- silently swallows EVERYTHING
```

**Fix:** Use `.maybe_single()` (returns `None` instead of raising) if the library supports it, or explicitly handle expected exceptions and log unexpected ones:

```python
try:
    appt_result = supabase.table("appointments").select("id").eq(...).execute()
    if appt_result.data:
        supabase.table("appointments").update({...}).eq(...).execute()
except Exception as e:
    logger.error(f"Failed to update appointment payment status: {e}")
```

### WR-04: Duplicate route definition -- PATCH /appointments/{appointment_id}/status

**Files:**
- `backend/app/api/appointments.py:110`
- `backend/app/api/attendance.py:150`

**Issue:** Both `appointments.py` and `attendance.py` define `@router.patch("/{appointment_id}/status")` under the `/appointments` prefix. Both routers are registered in `main.py` (lines 222-223). Since `appointment_router` is registered first, the `attendance.py` endpoint is shadowed and never receives requests. This is dead code that creates confusion about which handler is active. Although both endpoints delegate to the same `update_appointment_status_internal` function, the duplicate registration makes the attendance.py route unreachable.

**Fix:** Remove the duplicate route from `attendance.py`. The `appointments.py` endpoint already imports and delegates to `update_appointment_status_internal` from attendance. Only one route definition is needed.

### WR-05: Finance upsert/insert fallback masks connection errors

**File:** `backend/app/api/finance.py:1814-1817`

**Issue:** The month-closure upsert uses a try/except fallback pattern where any upsert failure triggers a blind insert. This incorrectly treats ALL errors as "row already exists" when they could be network errors, auth errors, or schema violations. On a transient network error the upsert fails, the insert is attempted, and if the insert succeeds (because the row wasn't actually created), it creates a duplicate.

```python
try:
    supabase.table("finance_month_closures").upsert(closure_data, on_conflict="id").execute()
except Exception:
    supabase.table("finance_month_closures").insert(closure_data).execute()  # <-- blind retry
```

**Fix:** Remove the fallback entirely since `upsert` with `on_conflict="id"` handles both create and update correctly. Or catch only the specific duplicate key error:

```python
from supabase import APIError
try:
    supabase.table("finance_month_closures").upsert(...).execute()
except APIError as e:
    if "duplicate key" in str(e).lower():
        supabase.table("finance_month_closures").update(...).execute()
    else:
        raise
```

## Info

### IN-01: Dead code -- fetchPatients function defined but never called

**File:** `frontend/src/components/agenda/AgendaCalendar.vue:42-48`

**Issue:** The `fetchPatients` function is defined but never invoked anywhere in the component. Patient data is already fetched in `onMounted` (line 35-39), making `fetchPatients` a dead code path.

```typescript
const fetchPatients = async () => {  // <-- never called
    try {
        patients.value = await api.get('/patients/')
    } catch (e) {
        console.error('Failed to fetch patients', e)
    }
}
```

**Fix:** Remove the unused `fetchPatients` function.

### IN-02: Empty appointmentId passed to BillingSummary

**File:** `frontend/src/components/agenda/AgendaCalendar.vue:232`

**Issue:** The `appointmentId` prop of `BillingSummary` is hardcoded to an empty string:
```html
<BillingSummary
    ...
    appointment-id=""
    ...
/>
```
The prop is currently unused in the `BillingSummary` template, but its presence as a required prop receiving an empty string suggests either the prop was intended for future use or the binding was forgotten.

### IN-03: Duplicate alias for Agenda route

**File:** `frontend/src/router/index.ts:249`

**Issue:** The `/agenda` route definition has `alias: ['/agenda', '/calendario']`, but the path is already `/agenda` which makes the first alias `/agenda` a duplicate:

```typescript
{
    path: '/agenda',
    alias: ['/agenda', '/calendario'],  // '/agenda' is redundant
    ...
}
```

**Fix:** Remove the duplicate alias: `alias: ['/calendario']`

---

_Reviewed: 2026-05-29T16:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
