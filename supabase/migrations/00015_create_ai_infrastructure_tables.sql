-- Migration 00015: Create AI infrastructure tables
-- AI-01: Pre-consultation report
-- AI-02: Post-consultation summary
-- AI-03: Crisis detection in WhatsApp messages
-- Tables: ai_pre_reports, ai_daily_runs, ai_usage_logs, ai_status

-- ============================================================
-- 1. Create ai_pre_reports table
-- ============================================================

create table public.ai_pre_reports (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  patient_id uuid references public.patients(id) on delete set null,
  appointment_id uuid references public.appointments(id) on delete set null,
  report_content jsonb,
  status text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_ai_pre_reports_psychologist_id on public.ai_pre_reports(psychologist_id);
create index idx_ai_pre_reports_patient_id on public.ai_pre_reports(patient_id);
create index idx_ai_pre_reports_appointment_id on public.ai_pre_reports(appointment_id);
create index idx_ai_pre_reports_created_at on public.ai_pre_reports(created_at);

create trigger on_ai_pre_reports_updated
  before update on public.ai_pre_reports
  for each row execute procedure public.handle_updated_at();

alter table public.ai_pre_reports enable row level security;

create policy "Users can view own AI pre-reports"
  on public.ai_pre_reports for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own AI pre-reports"
  on public.ai_pre_reports for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own AI pre-reports"
  on public.ai_pre_reports for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own AI pre-reports"
  on public.ai_pre_reports for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 2. Create ai_daily_runs table
-- ============================================================

create table public.ai_daily_runs (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  run_date date not null,
  status text,
  results jsonb,
  created_at timestamptz default now()
);

create index idx_ai_daily_runs_psychologist_id on public.ai_daily_runs(psychologist_id);
create index idx_ai_daily_runs_run_date on public.ai_daily_runs(run_date);

alter table public.ai_daily_runs enable row level security;

create policy "Users can view own AI daily runs"
  on public.ai_daily_runs for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own AI daily runs"
  on public.ai_daily_runs for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own AI daily runs"
  on public.ai_daily_runs for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own AI daily runs"
  on public.ai_daily_runs for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 3. Create ai_usage_logs table
-- ============================================================

create table public.ai_usage_logs (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  model_id text not null,
  input_tokens int,
  output_tokens int,
  duration_ms int,
  created_at timestamptz default now()
);

create index idx_ai_usage_logs_psychologist_id on public.ai_usage_logs(psychologist_id);
create index idx_ai_usage_logs_model_id on public.ai_usage_logs(model_id);
create index idx_ai_usage_logs_created_at on public.ai_usage_logs(created_at);

alter table public.ai_usage_logs enable row level security;

create policy "Users can view own AI usage logs"
  on public.ai_usage_logs for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own AI usage logs"
  on public.ai_usage_logs for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own AI usage logs"
  on public.ai_usage_logs for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own AI usage logs"
  on public.ai_usage_logs for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 4. Create ai_status table
-- ============================================================

create table public.ai_status (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  is_enabled boolean default false,
  config jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_ai_status_psychologist_id on public.ai_status(psychologist_id);

create trigger on_ai_status_updated
  before update on public.ai_status
  for each row execute procedure public.handle_updated_at();

alter table public.ai_status enable row level security;

create policy "Users can view own AI status"
  on public.ai_status for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own AI status"
  on public.ai_status for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own AI status"
  on public.ai_status for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own AI status"
  on public.ai_status for delete
  using (psychologist_id = auth.uid());
