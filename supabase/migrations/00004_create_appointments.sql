-- Migration 00004: Create appointments table (schema for Phase 2)
-- D-03: UUID PK via gen_random_uuid()
-- D-04: One policy per operation
-- D-05: created_at/updated_at with trigger auto-update

-- ============================================================
-- 1. Create appointments table
-- ============================================================

create table public.appointments (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  patient_id uuid references public.patients(id) on delete set null,
  title text,
  date date not null,
  time time,
  duration_minutes integer default 50,
  status text default 'agendado',
  notes text,
  color text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- ============================================================
-- 2. Index for tenant isolation queries
-- ============================================================

create index idx_appointments_psychologist_id on public.appointments(psychologist_id);
create index idx_appointments_patient_id on public.appointments(patient_id);
create index idx_appointments_date on public.appointments(date);

-- ============================================================
-- 3. Attach updated_at trigger
-- ============================================================

create trigger on_appointments_updated
  before update on public.appointments
  for each row execute procedure public.handle_updated_at();

-- ============================================================
-- 4. RLS: Enable + Policies
-- ============================================================

alter table public.appointments enable row level security;

create policy "Users can view own appointments"
  on public.appointments for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own appointments"
  on public.appointments for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own appointments"
  on public.appointments for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own appointments"
  on public.appointments for delete
  using (psychologist_id = auth.uid());
