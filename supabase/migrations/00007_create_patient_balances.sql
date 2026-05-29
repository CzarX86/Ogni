-- Migration 00007: Create patient_balances table (schema for Phase 2)
-- D-03: UUID PK via gen_random_uuid()
-- D-04: One policy per operation
-- D-05: created_at/updated_at with trigger auto-update
--
-- NOTE: patient_id has no UNIQUE constraint. This was an intentional design
-- choice to allow point-in-time balance snapshots (append-only history).
-- If the requirement changes to store only a single current balance per
-- patient, add: create unique index idx_patient_balances_patient_id
-- on public.patient_balances(patient_id);

-- ============================================================
-- 1. Create patient_balances table
-- ============================================================

create table public.patient_balances (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  patient_id uuid not null references public.patients(id) on delete cascade,
  balance numeric(10,2) default 0.0,
  last_calculated_at timestamptz,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- ============================================================
-- 2. Index for tenant isolation queries
-- ============================================================

create index idx_patient_balances_psychologist_id on public.patient_balances(psychologist_id);
create index idx_patient_balances_patient_id on public.patient_balances(patient_id);

-- ============================================================
-- 3. Attach updated_at trigger
-- ============================================================

create trigger on_patient_balances_updated
  before update on public.patient_balances
  for each row execute procedure public.handle_updated_at();

-- ============================================================
-- 4. RLS: Enable + Policies
-- ============================================================

alter table public.patient_balances enable row level security;

create policy "Users can view own patient balances"
  on public.patient_balances for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own patient balances"
  on public.patient_balances for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own patient balances"
  on public.patient_balances for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own patient balances"
  on public.patient_balances for delete
  using (psychologist_id = auth.uid());
