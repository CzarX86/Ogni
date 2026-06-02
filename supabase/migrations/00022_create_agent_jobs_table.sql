-- Migration 00022: Create ai_action_jobs and fix ai_action_events schema
-- Replaces Firestore: ai_action_jobs, ai_action_events
-- Used by app.services.agent_action_executor.AgentActionExecutor

-- 1. Drop old ai_action_events (created in 00020 with wrong schema for AgentActionExecutor)
drop table if exists public.ai_action_events cascade;

-- 2. Create ai_action_jobs table
create table public.ai_action_jobs (
  id text primary key,
  tenant_id text not null,
  action_id text,
  action_type text,
  criticality text,
  depends_on text[],
  idempotency_key text,
  plan jsonb,
  status text not null default 'QUEUED',
  attempt_count integer default 0,
  max_attempts integer default 5,
  next_run_at timestamptz,
  context_type text,
  context_id text,
  queue_wait_ms double precision default 0,
  exec_ms double precision default 0,
  success_rate double precision default 0,
  last_result jsonb,
  cancel_requested boolean default false,
  cancel_reason text,
  canceled_at timestamptz,
  started_at timestamptz,
  completed_at timestamptz,
  failed_at timestamptz,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_ai_action_jobs_status on public.ai_action_jobs(status, next_run_at);
create index idx_ai_action_jobs_tenant_id on public.ai_action_jobs(tenant_id);

alter table public.ai_action_jobs enable row level security;

create policy "Service role manages ai_action_jobs"
  on public.ai_action_jobs for all
  using (true)
  with check (true);

-- 3. Create ai_action_events table with correct schema
create table public.ai_action_events (
  id text primary key,
  tenant_id text not null,
  job_id text,
  action_id text,
  action_type text,
  event_type text,
  message text,
  payload jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_ai_action_events_job_id on public.ai_action_events(job_id);
create index idx_ai_action_events_tenant_id on public.ai_action_events(tenant_id);

alter table public.ai_action_events enable row level security;

create policy "Service role manages ai_action_events"
  on public.ai_action_events for all
  using (true)
  with check (true);
