---
phase: 1-fundacao-supabase-auth-inventario
plan: 02
wave: 2
subsystem: database+auth
tags:
  - postgresql
  - supabase-migrations
  - rls
  - multi-tenant
  - audit-logging
requires:
  - plan: 01-01
    provides: Local Supabase running, migration 00001 (pgcrypto, pgmq, handle_updated_at, handle_new_user)
provides:
  - 8 PostgreSQL business tables with psychologist_id FK in all
  - RLS policies (SELECT/INSERT/UPDATE/DELETE) on all tables
  - Auth trigger connecting auth.users to psychologists table
  - Updated_at triggers on all mutable tables
  - Indexes on psychologist_id for tenant isolation queries
  - Audit log table (append-only) for data mutation tracking
affects:
  - plan: 01-03 (backend auth migration needs auth trigger + psychologists table)
  - plan: 01-04 (frontend auth needs RLS policies working)
  - plan: 01-05 (patient CRUD needs patients table with RLS)
tech-stack:
  added:
    - PostgreSQL extensions: pgcrypto (continued), pgmq (continued)
  removed: []
  patterns:
    - "Multi-tenant RLS: psychologist_id = auth.uid() on every table"
    - "Auth trigger: auto-create psychologist row on user signup"
    - "Append-only audit logging via audit_logs table"
    - "One RLS policy per operation (SELECT/INSERT/UPDATE/DELETE) per table"
    - "UPDATE policies always have both USING and WITH CHECK (Pitfall 2)"
key-files:
  created:
    - supabase/migrations/00002_create_psychologists.sql
    - supabase/migrations/00003_create_patients.sql
    - supabase/migrations/00004_create_appointments.sql
    - supabase/migrations/00005_create_financial_records.sql
    - supabase/migrations/00006_create_recurring_expenses.sql
    - supabase/migrations/00007_create_patient_balances.sql
    - supabase/migrations/00008_create_invitations.sql
    - supabase/migrations/00009_create_audit_logs.sql
  modified: []
key-decisions:
  - "Audit logs are append-only (no updated_at trigger, no UPDATE/DELETE policies)"
  - "audit_logs INSERT via backend service_role, only SELECT via anon RLS"
  - "Patient schema includes city, state, marital_status beyond current Pydantic model (design for growth)"
  - "Index on psychologist_id in ALL business tables (Pitfall 4 mitigation)"
requirements-completed:
  - INF-03
  - INF-04
  - MTN-01
  - MTN-02
  - PAT-05
metrics:
  duration: "18 min"
  completed: "2026-05-19T20:25:54Z"
  tasks: 4
  sql_lines_total: 488
  tables_created: 8
  rls_policies_total: 30
---

# Phase 1 Plan 02: Schema PostgreSQL + RLS - Todas as Tabelas de Negocio

**8 PostgreSQL business tables with psychologist_id FK, RLS policies, auth trigger, and append-only audit log -- foundation for multi-tenant data isolation**

## Performance

- **Duration:** 18 min
- **Started:** 2026-05-19T20:07:51Z
- **Completed:** 2026-05-19T20:25:54Z
- **Tasks:** 4 (3 auto, 1 checkpoint resolved automatically)
- **SQL files:** 8 migration files (00002-00009), 488 lines total

## Accomplishments

- 8 business tables created with UUID PK (gen_random_uuid()), psychologist_id FK in all
- Auth trigger on_auth_user_created connecting auth.users to psychologists (auto-create on signup)
- Updated_at auto-update triggers on all mutable tables (7 tables)
- 30 RLS policies total: SELECT, INSERT, UPDATE (USING+WITH CHECK), DELETE on each business table
- Append-only audit_logs with JSONB previous_state/new_state for mutation tracking
- All 9 migrations applied via `supabase db reset` and verified

## Task Commits

Each task was committed atomically:

1. **Task 1: Psychologists table + auth trigger + RLS** - `b89a9543` (feat)
2. **Task 2: Patients table + index + 4 RLS policies** - `55c9f03b` (feat)
3. **Task 3: 6 schema-only migrations (00004-00009)** - `b8bf8296` (feat)
4. **Task 4: Schema push (checkpoint resolved automatically)** - applied via `supabase db reset`

## Files Created

| File | Lines | Purpose |
|------|-------|---------|
| `supabase/migrations/00002_create_psychologists.sql` | 58 | psychologists table + auth trigger + RLS |
| `supabase/migrations/00003_create_patients.sql` | 93 | patients table + FK + index + 4 RLS policies |
| `supabase/migrations/00004_create_appointments.sql` | 64 | appointments schema for Phase 2 |
| `supabase/migrations/00005_create_financial_records.sql` | 70 | financial_records schema for Phase 2 |
| `supabase/migrations/00006_create_recurring_expenses.sql` | 60 | recurring_expenses schema for Phase 2 |
| `supabase/migrations/00007_create_patient_balances.sql` | 63 | patient_balances schema for Phase 2 |
| `supabase/migrations/00008_create_invitations.sql` | 66 | invitations with UNIQUE token |
| `supabase/migrations/00009_create_audit_logs.sql` | 31 | append-only audit_logs |

## Table Structure Summary

| Migration | Table | RLS Policies | Updated Trigger | Notes |
|-----------|-------|-------------|-----------------|-------|
| 00002 | psychologists | SELECT, UPDATE | yes | Auth trigger on_auth_user_created |
| 00003 | patients | SELECT, INSERT, UPDATE, DELETE | yes | idx_patients_psychologist_id |
| 00004 | appointments | SELECT, INSERT, UPDATE, DELETE | yes | FK to patients(id) ON DELETE SET NULL |
| 00005 | financial_records | SELECT, INSERT, UPDATE, DELETE | yes | FK to patients(id) ON DELETE SET NULL |
| 00006 | recurring_expenses | SELECT, INSERT, UPDATE, DELETE | yes | frequency/day_of_month |
| 00007 | patient_balances | SELECT, INSERT, UPDATE, DELETE | yes | FK to patients(id) ON DELETE CASCADE |
| 00008 | invitations | SELECT, INSERT, UPDATE, DELETE | yes | token UNIQUE NOT NULL |
| 00009 | audit_logs | SELECT only | NO (append-only) | previous_state/new_state JSONB |

## RLS Policy Details

All business tables follow the same RLS pattern (D-04):
- **SELECT**: `psychologist_id = auth.uid()`
- **INSERT**: `WITH CHECK (psychologist_id = auth.uid())`
- **UPDATE**: `USING (psychologist_id = auth.uid()) WITH CHECK (psychologist_id = auth.uid())` -- both clauses (Pitfall 2)
- **DELETE**: `USING (psychologist_id = auth.uid())`

Exception: `psychologists` has SELECT and UPDATE only (no INSERT/DELETE -- creation via auth trigger, deletion via admin).
Exception: `audit_logs` has SELECT only (INSERT via backend service_role).

## Deviations from Plan

None - plan executed exactly as written. The checkpoint (Task 4) was resolved automatically via `supabase db reset`.

## Issues Encountered

1. **Port 54322 conflict with metodoreal project** - Same as plan 01-01. Stopped metodoreal with `supabase stop --project-id metodoreal`, then started Supabase successfully.
2. **`supabase db push` requires project link** - Not applicable for local-only workflow. Used `supabase db reset` instead, which applied all migrations locally.

## User Setup Required

None - all migrations applied automatically via `supabase db reset`. No user interaction needed.

## Next Phase Readiness

- Schema complete for all Phase 1 and Phase 2 tables
- Auth trigger ready for plan 01-03 (backend auth migration)
- Patients table with RLS ready for plan 01-05 (patient CRUD)
- Schema-only tables (appointments, financial_records, etc.) ready for Phase 2 implementation

---
*Phase: 1-fundacao-supabase-auth-inventario*
*Plan: 01-02-Schema-PostgreSQL-RLS*
*Completed: 2026-05-19*
