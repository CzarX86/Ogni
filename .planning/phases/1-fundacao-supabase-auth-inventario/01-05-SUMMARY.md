---
phase: 1-fundacao-supabase-auth-inventario
plan: 05
subsystem: backend
tags:
  - migration
  - patient-crud
  - supabase-py
  - postgresql
  - tdd
dependency_graph:
  requires:
    - 01-02 (schema: patients table)
    - 01-03 (backend auth: supabase-py client)
    - 01-04 (frontend auth)
  provides:
    - Patient CRUD via supabase-py (BCK-02)
    - Tenant isolation via psychologist_id FK in all queries (PAT-05)
  affects:
    - backend/app/api/patients.py
    - backend/app/services/supabase.py
tech_stack:
  added:
    - supabase (Python) v2.30+ — get_supabase_client() singleton with service_role key
  patterns:
    - Service-role client for backend-originated queries with explicit tenant filter
    - Soft-delete via active=False at application layer (no schema-level soft-delete per D-05)
key_files:
  created:
    - backend/app/services/supabase.py (26 lines)
    - backend/tests/test_patients_supabase.py (503 lines, TDD tests)
  modified:
    - backend/app/api/patients.py (+100 lines, -23 lines)
decisions:
  - "Use supabase-py insert with Python-generated UUID from Patient.model_dump() rather than relying on Postgres DEFAULT gen_random_uuid()"
  - "keep firebase_service import for Phase 4 bridge endpoints (evolution_notes, trackers, AI)"
metrics:
  duration: "~8 minutes"
  completed_date: "2026-05-19"
---

# Phase 1 Plan 05: Patient CRUD Migration to supabase-py Summary

Migrate patient CRUD endpoints from `firebase_service` (Firestore) to `supabase-py` (PostgreSQL), with search/filter/pagination on list_patients and reactivation endpoint. TDD with 13 tests across two tasks.

## Key Commits

| Commit | Type | Description |
|--------|------|-------------|
| `6849d04a` | test(05) | Add failing tests for patient CRUD migration to supabase-py (Task 1 RED) |
| `25630e2d` | feat(05) | Migrate patient CRUD endpoints from firebase_service to supabase-py (Task 1 GREEN) |
| `08cff8ae` | test(05) | Add failing tests for search/filter/reactivate (Task 2 RED) |
| `e1deda3f` | feat(05) | Add search/filter query params and reactivate endpoint (Task 2 GREEN) |

## Files Created/Modified

- **`backend/app/services/supabase.py`** (new) — Supabase client singleton with `get_supabase_client()`. Uses service_role key for backend-originated DB queries. All consumers must include explicit `psychologist_id` filter (Pitfall 3 mitigation).
- **`backend/app/api/patients.py`** (modified) — All patient CRUD endpoints migrated to supabase-py. firebase_service import retained for evolution_notes, trackers, AI endpoints (bridge until Phase 4).
- **`backend/tests/test_patients_supabase.py`** (new) — 13 TDD tests verifying supabase-py integration with mocked dependencies.

## Implementation Details

### Migrated Endpoints

| Endpoint | Supabase-py Operation | Tenant Isolation |
|----------|----------------------|------------------|
| `POST /patients` | `table("patients").insert(data)` | psychologist_id in payload |
| `GET /patients` | `table("patients").select("*").eq(...).or_().order().range()` | psychologist_id + active filter |
| `GET /patients/{id}` | `table("patients").select("*").eq("id").eq("psychologist_id")` | Dual filter |
| `PUT /patients/{id}` | `table("patients").update(data).eq("id").eq("psychologist_id")` | Dual filter |
| `DELETE /patients/{id}` | `table("patients").update({"active": False}).eq(...)` | Soft-delete + tenant filter |
| `POST /patients/{id}/avatar/refresh` | select + update via supabase-py | Dual filter on all queries |
| `POST /patients/{id}/reactivate` | `table("patients").update({"active": True}).eq(...)` | Dual filter |

### Query Parameters for `GET /patients`

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `search` | Optional[str] | None | Text search on name, phone, email, cpf via `or_()` + `ilike()` |
| `active` | Optional[bool] | True | Filter by active status |
| `sort_by` | str | "name" | Sort field |
| `sort_order` | str | "asc" | Sort direction |
| `limit` | int | 50 | Max results (max 200) |
| `offset` | int | 0 | Pagination offset |

### Tenant Isolation

Every database query includes `psychologist_id` filter. This is enforced at the application layer because the backend uses `service_role` key which bypasses Row-Level Security (RLS). This is the standard pattern for Phases 1-4: application-layer tenant isolation with RLS as defense-in-depth.

### Non-migrated Endpoints

The following endpoints retain `firebase_service` and have a `# TODO Phase 4` comment:
- `list_evolution_notes`, `create_evolution_note`, `process_evolution_note`
- `list_patient_trackers`, `create_patient_tracker`, `update_patient_tracker`, `delete_patient_tracker`
- `generate_trackers_with_ai`
- `list_all_evolution_notes`

## Deviations from Plan

None — plan executed exactly as written.

## Threat Surface Scan

No new threat surface introduced. The `supabase.py` singleton uses service_role key for database access (already scoped to localhost in development). All patient queries include explicit tenant filter, mitigating T-05-01 through T-05-04 per the threat model. The `ilike()` search uses supabase-py parameterized queries (not string interpolation), mitigating T-05-05 (SQL injection).

## TDD Gate Compliance

- Commit 1 (RED gate): `6849d04a` — `test(05)` with 7 failing tests for Task 1
- Commit 2 (GREEN gate): `25630e2d` — `feat(05)` with all 7 passing
- Commit 3 (RED gate): `08cff8ae` — `test(05)` with 5 failing tests for Task 2
- Commit 4 (GREEN gate): `e1deda3f` — `feat(05)` with all 13 passing

RED/GREEN cycle properly followed for both tasks. No refactor phase needed.

## Self-Check: PASSED

Verification commands:
- `grep -c "get_supabase_client" backend/app/api/patients.py` = 7
- `grep -c "supabase.table" backend/app/api/patients.py` = 7
- `grep -c "firebase_service" backend/app/api/patients.py` = 20 (retained for bridge endpoints)
- `grep -c "search" backend/app/api/patients.py` = 5
- `grep -c "ilike" backend/app/api/patients.py` = 1
- `grep -c "range" backend/app/api/patients.py` = 1
- All 13 tests pass
- Syntax valid for both .py files
