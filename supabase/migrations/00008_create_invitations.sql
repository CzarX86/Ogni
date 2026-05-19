-- Migration 00008: Create invitations table (schema for Phase 2)
-- D-03: UUID PK via gen_random_uuid()
-- D-04: One policy per operation
-- D-05: created_at/updated_at with trigger auto-update

-- ============================================================
-- 1. Create invitations table
-- ============================================================

create table public.invitations (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  patient_id uuid references public.patients(id) on delete cascade,
  token text unique not null,
  expires_at timestamptz,
  status text default 'pending',
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- ============================================================
-- 2. Index for tenant isolation queries
-- ============================================================

create index idx_invitations_psychologist_id on public.invitations(psychologist_id);
create index idx_invitations_patient_id on public.invitations(patient_id);
create index idx_invitations_token on public.invitations(token);

-- ============================================================
-- 3. Attach updated_at trigger
-- ============================================================

create trigger on_invitations_updated
  before update on public.invitations
  for each row execute procedure public.handle_updated_at();

-- ============================================================
-- 4. RLS: Enable + Policies
-- ============================================================

alter table public.invitations enable row level security;

create policy "Users can view own invitations"
  on public.invitations for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own invitations"
  on public.invitations for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own invitations"
  on public.invitations for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own invitations"
  on public.invitations for delete
  using (psychologist_id = auth.uid());
