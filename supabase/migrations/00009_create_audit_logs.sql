-- Migration 00009: Create audit_logs table
-- Append-only log for tracking data mutations
-- D-03: UUID PK via gen_random_uuid()
-- NOTE: audit_logs does NOT have updated_at trigger (append-only)

-- ============================================================
-- 1. Create audit_logs table
-- ============================================================

create table public.audit_logs (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null,
  user_id text,
  action text not null,
  collection text not null,
  doc_id text,
  previous_state jsonb,
  new_state jsonb,
  created_at timestamptz default now()
);

-- ============================================================
-- 2. Indexes for queries
-- ============================================================

create index idx_audit_logs_psychologist_id on public.audit_logs(psychologist_id);
create index idx_audit_logs_collection on public.audit_logs(collection);
create index idx_audit_logs_created_at on public.audit_logs(created_at);

-- ============================================================
-- 3. RLS: Enable + Policies
-- NOTE: INSERT via backend with service_role key. Only SELECT exposed to users.
-- ============================================================

alter table public.audit_logs enable row level security;

-- SELECT: user can only view their own audit logs
create policy "Users can view own audit logs"
  on public.audit_logs for select
  using (psychologist_id = auth.uid());
