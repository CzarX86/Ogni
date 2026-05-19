-- Migration 00005: Create financial_records table (schema for Phase 2)
-- D-03: UUID PK via gen_random_uuid()
-- D-04: One policy per operation
-- D-05: created_at/updated_at with trigger auto-update

-- ============================================================
-- 1. Create financial_records table
-- ============================================================

create table public.financial_records (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  patient_id uuid references public.patients(id) on delete set null,
  type text not null,
  value numeric(10,2) not null,
  due_date date,
  paid_date date,
  status text default 'pending',
  description text,
  payment_method text,
  installment_count integer default 1,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- ============================================================
-- 2. Index for tenant isolation queries
-- ============================================================

create index idx_financial_records_psychologist_id on public.financial_records(psychologist_id);
create index idx_financial_records_patient_id on public.financial_records(patient_id);
create index idx_financial_records_due_date on public.financial_records(due_date);

-- ============================================================
-- 3. Attach updated_at trigger
-- ============================================================

create trigger on_financial_records_updated
  before update on public.financial_records
  for each row execute procedure public.handle_updated_at();

-- ============================================================
-- 4. RLS: Enable + Policies
-- ============================================================

alter table public.financial_records enable row level security;

create policy "Users can view own financial records"
  on public.financial_records for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own financial records"
  on public.financial_records for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own financial records"
  on public.financial_records for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own financial records"
  on public.financial_records for delete
  using (psychologist_id = auth.uid());
