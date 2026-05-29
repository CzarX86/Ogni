-- Migration 00016: Create patient_follow_ups table
-- SUP-02: Dynamic clinical trackers (metricas customizadas por paciente)
-- Enables psychologists to track custom metrics per patient over time

-- ============================================================
-- 1. Create patient_follow_ups table
-- ============================================================

create table public.patient_follow_ups (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  patient_id uuid not null references public.patients(id) on delete cascade,
  metric_key text not null,
  metric_value jsonb,
  notes text,
  tracked_at timestamptz,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- ============================================================
-- 2. Indexes for tenant isolation and common queries
-- ============================================================

create index idx_patient_follow_ups_psychologist_id on public.patient_follow_ups(psychologist_id);
create index idx_patient_follow_ups_patient_id on public.patient_follow_ups(patient_id);
create index idx_patient_follow_ups_metric_key on public.patient_follow_ups(metric_key);
create index idx_patient_follow_ups_tracked_at on public.patient_follow_ups(tracked_at);

-- ============================================================
-- 3. Attach updated_at trigger
-- ============================================================

create trigger on_patient_follow_ups_updated
  before update on public.patient_follow_ups
  for each row execute procedure public.handle_updated_at();

-- ============================================================
-- 4. RLS: Enable + Policies
-- ============================================================

alter table public.patient_follow_ups enable row level security;

create policy "Users can view own patient follow-ups"
  on public.patient_follow_ups for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own patient follow-ups"
  on public.patient_follow_ups for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own patient follow-ups"
  on public.patient_follow_ups for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own patient follow-ups"
  on public.patient_follow_ups for delete
  using (psychologist_id = auth.uid());
