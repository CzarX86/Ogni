---
phase: 1-fundacao-supabase-auth-inventario
reviewed: 2026-05-29T14:00:00Z
depth: standard
files_reviewed: 25
files_reviewed_list:
  - backend/.env.example
  - backend/app/api/patients.py
  - backend/app/services/supabase.py
  - backend/tests/test_patients_supabase.py
  - frontend/.env.example
  - frontend/package.json
  - frontend/src/composables/useAuth.ts
  - frontend/src/router/index.ts
  - frontend/src/services/api.ts
  - frontend/src/services/firebase.ts
  - frontend/src/services/supabase.ts
  - frontend/src/views/Login.vue
  - frontend/src/views/Onboarding.vue
  - supabase/.gitignore
  - supabase/config.toml
  - supabase/migrations/00001_initial_schema.sql
  - supabase/migrations/00002_create_psychologists.sql
  - supabase/migrations/00003_create_patients.sql
  - supabase/migrations/00004_create_appointments.sql
  - supabase/migrations/00005_create_financial_records.sql
  - supabase/migrations/00006_create_recurring_expenses.sql
  - supabase/migrations/00007_create_patient_balances.sql
  - supabase/migrations/00008_create_invitations.sql
  - supabase/migrations/00009_create_audit_logs.sql
  - supabase/seed.sql
findings:
  critical: 1
  warning: 7
  info: 4
  total: 12
status: issues_found
---

# Phase 1: Code Review Report

**Reviewed:** 2026-05-29T14:00:00Z
**Depth:** standard
**Files Reviewed:** 25
**Status:** issues_found

## Summary

This review covers the Supabase foundation layer: backend patient CRUD endpoints (FastAPI), frontend auth infrastructure (Vue 3 / TypeScript), and the full Supabase schema migration chain (9 migrations + seed).

The codebase shows good structural design with proper tenant isolation patterns (psychologist_id filtering throughout), RLS policies on all tables, and careful migration from Firebase to Supabase. However, there is one blocker: an unreachable endpoint caused by route registration order. Several warnings around stale reactivity, unvalidated input, and misplaced redirects should also be addressed.

## Critical Issues

### CR-01: Endpoint `/patients/evolution-notes/all` is unreachable -- shadowed by `{note_id}` dynamic route

**File:** `backend/app/api/patients.py:332` and `:652`
**Issue:** The route `GET /evolution-notes/all` (line 652) is registered AFTER `GET /evolution-notes/{note_id}` (line 332). Since Starlette/FastAPI matches routes in registration order, and `{note_id}` is a dynamic path parameter, any request to `GET /patients/evolution-notes/all` will match the `{note_id}` route with `note_id = "all"` -- the `list_all_evolution_notes` handler at line 652 is never reached. This is a dead-code path that silently does nothing.

**Fix:** Register `/evolution-notes/all` BEFORE `/evolution-notes/{note_id}`. Move the block starting at line 652 (the `list_all_evolution_notes` function) to be placed immediately after line 276 (before the search route that starts at line 278), or at minimum before the `{note_id}` route at line 332. Also consider whether this endpoint has duplicate semantics with the `search` endpoint at line 278.

```python
# Move this block BEFORE line 332 (before get_evolution_note)
@router.get("/evolution-notes/all")
async def list_all_evolution_notes(psychologist_id: str = Depends(get_psychologist_id)):
    ...
```

## Warnings

### WR-01: `isAuthenticated` is a non-reactive stale boolean in useAuth.ts

**File:** `frontend/src/composables/useAuth.ts:15`
**Issue:** `const isAuthenticated = !!user.value` captures the primitive value of `user.value` at the moment `useAuth()` is called. It is a plain `const boolean`, NOT a `computed ref`. If the user signs in or out after the composable has been acquired by a component, `isAuthenticated` remains stale and Vue will not re-render components depending on it. This defeats the purpose of the `useAuth()` composable pattern.

**Fix:** Replace with a computed ref:

```typescript
const isAuthenticated = computed(() => !!user.value)
```

**Note:** This also requires importing `computed` from `vue` at the top of the file.

### WR-02: `update_patient` accepts raw `dict` without Pydantic validation (data integrity risk)

**File:** `backend/app/api/patients.py:158`
**Issue:** The parameter `updates: dict` accepts any arbitrary JSON object with zero schema validation. A client can send protected fields like `"psychologist_id"` or `"id"` in the update payload. While the `.eq("psychologist_id", psychologist_id)` filter in the WHERE clause prevents cross-tenant data leaks, the SET payload itself could overwrite the `psychologist_id` for the current user's own patients, effectively orphaning them from the user's account. Additionally, there is no type coercion or field validation, and no OpenAPI documentation is generated for the request body.

**Fix:** Create and use a `PatientUpdate` Pydantic model. Import it from schemas and use it as the request body type:

```python
# In backend/app/models/schemas.py (or wherever PatientUpdate is defined):
class PatientUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    # ... other updatable fields ...
    # Explicitly OMIT psychologist_id

# In patients.py:
from app.models.schemas import PatientUpdate

@router.put("/{patient_id}")
async def update_patient(
    patient_id: str,
    updates: PatientUpdate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    existing = _get_owned_patient(patient_id, psychologist_id)
    update_data = updates.model_dump(exclude_unset=True, exclude_none=True)
    # ... proceed with avatar resolution ...
```

### WR-03: `sort_by` parameter passed directly to `order()` without column allowlist validation

**File:** `backend/app/api/patients.py:142`
**Issue:** The `sort_by` query parameter is a user-supplied string passed directly to `supabase.table().order()`. Although supabase-py (via PostgREST) typically parameterizes column names as URL path segments (mitigating SQL injection), a column name that does not exist on the table will cause a PostgREST error (500 response). An attacker could probe for column names or cause denial of service via invalid sort fields.

**Fix:** Validate `sort_by` against an allowlist of known sortable column names:

```python
ALLOWED_SORT_COLUMNS = {"name", "created_at", "updated_at", "phone", "email", "active", "birth_date"}

@router.get("", response_model=List[Patient])
async def list_patients(
    ...
    sort_by: str = Query("name"),
    ...
):
    if sort_by not in ALLOWED_SORT_COLUMNS:
        sort_by = "name"  # or raise HTTPException(400)
    ...
```

### WR-04: Onboarding redirects to public LandingPage instead of Dashboard

**File:** `frontend/src/views/Onboarding.vue:211`
**Issue:** After completing onboarding, `router.push('/')` sends the user to the public Landing page (`LandingPage.vue`), not to the authenticated Dashboard where they actually need to be. This forces an extra navigation step and is confusing.

```typescript
// Line 211:
toast.success('Configuração inicial concluída!')
router.push('/')  // BUG: should be '/dashboard'
```

**Fix:**

```typescript
router.push('/dashboard')
```

### WR-05: CRP input stores formatted value (with slash) in the model

**File:** `frontend/src/views/Onboarding.vue:116`
**Issue:** The `crpMasked` computed setter at line 116 stores the result of `formatCrp(value)` back into `profile.value.crp`. The `formatCrp` function returns the CRP with a `/` separator (e.g., `"12/34567"`). This formatted value is what gets serialized and sent to the backend via the profile API at line 208. If the backend or other consumers expect only the raw numeric CRP (e.g., `"1234567"`), this will cause data format mismatches and potential validation failures downstream.

**Fix:** Store only the normalized digit value, and apply formatting only for display:

```typescript
set: (value: string) => {
  profile.value.crp = normalizeCrpDigits(value)  // store raw digits only
}
```

### WR-06: `getHeaders()` in api.ts has no error handling for supabase session fetch

**File:** `frontend/src/services/api.ts:29`
**Issue:** The `getHeaders()` function calls `await supabase.auth.getSession()` without a try/catch. If this call throws (network error, Supabase client initialization failure, etc.), the exception propagates to every API call (`get`, `post`, `put`, `delete`, `patch`) since they all call `getHeaders()`. The API methods themselves also have no error handling around `getHeaders()` calls. An unhandled rejection in any API call would go uncaught at the application level.

**Fix:** Wrap the session fetch in a try/catch:

```typescript
async function getHeaders() {
    const headers: Record<string, string> = {
        "Content-Type": "application/json",
    }
    try {
        const { data: { session } } = await supabase.auth.getSession()
        if (session?.access_token) {
            headers["Authorization"] = `Bearer ${session.access_token}`
        }
    } catch {
        // Return headers without Authorization; the server will reject with 401
    }
    return headers
}
```

### WR-07: Missing catch-all 404 route in Vue Router

**File:** `frontend/src/router/index.ts:437`
**Issue:** The route definitions have no catch-all path. If a user navigates to an undefined path (e.g., a mistyped URL, a stale bookmark from a removed feature), Vue Router silently renders nothing -- the user sees a blank page with no navigation error or fallback content. This negatively impacts UX and debuggability.

**Fix:** Add a catch-all route at the end of the routes array:

```typescript
{
  path: '/:pathMatch(.*)*',
  name: 'NotFound',
  component: () => import('../views/NotFound.vue'),
  meta: { public: true }
}
```

Alternatively, redirect to Landing:

```typescript
{ path: '/:pathMatch(.*)*', redirect: '/' }
```

## Info

### IN-01: Duplicate route registrations for trailing-slash variants

**File:** `backend/app/api/patients.py:95-96`, `115-116`
**Issue:** Both `@router.post("")` and `@router.post("/")` (and similarly for `@router.get("")` and `@router.get("/")`) register the same handler under two overlapping paths. This generates duplicate entries in the OpenAPI schema and doubles path-matching work. FastAPI has a built-in `redirect_slashes` option that handles trailing-slash normalization automatically.

**Fix:** Register only one variant per endpoint pair. If client flexibility is needed, rely on FastAPI's `redirect_slashes`:

```python
# Remove one of each pair. Keep only:
@router.post("", response_model=str)
# and remove @router.post("/", ...)
```

### IN-02: `patient_follow_ups` table constant is a magic string

**File:** `backend/app/api/patients.py:31`
**Issue:** The table name `"patient_follow_ups"` is defined as a module constant at line 31 but this references a table that does NOT appear in the Supabase migration files (00001 through 00009). If this table is expected to exist by runtime, it is missing from the schema. If it is defined elsewhere (not in these migration files), the constant value `"patient_follow_ups"` should be verified against the actual table name.

**Fix:** Either add the `patient_follow_ups` table to the migration chain, or if it is defined externally, confirm the table name matches the database exactly.

### IN-03: `seed.sql` hardcoded UUIDs will not match auth.users UUIDs

**File:** `supabase/seed.sql:10-12`
**Issue:** The seed inserts use hardcoded UUIDs (`a0000000-...-000000000001`). For local development where auth.users rows are created via the `handle_new_user` trigger (which takes its UUID from the auth.users row), these hardcoded UUIDs would create duplicate or orphan psychologist records unless the auth.users rows happen to use the exact same UUIDs. This makes the seed potentially misleading during testing.

**Fix:** Either:
- Use `gen_random_uuid()` and don't specify explicit IDs (rely on the `default gen_random_uuid()`), or
- Add a comment that these seeds are intended for direct DB queries without auth, and note that they won't match session-derived `auth.uid()` values under RLS.

### IN-04: No unique constraint on `patient_balances.patient_id`

**File:** `supabase/migrations/00007_create_patient_balances.sql:13`
**Issue:** The `patient_balances` table references `patient_id` as a foreign key but has no unique constraint on it. This means a patient could theoretically have multiple balance rows, creating ambiguity for any query that needs "the" current balance. If this table is intended for point-in-time snapshots (append-only history), this is fine. If it is intended to store the current balance, a unique constraint on `patient_id` is needed.

**Fix:** If each patient should have exactly one current balance, add a unique constraint:

```sql
create unique index idx_patient_balances_patient_id on public.patient_balances(patient_id);
```

---

_Reviewed: 2026-05-29T14:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
