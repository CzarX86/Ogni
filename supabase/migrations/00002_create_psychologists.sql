-- Migration 00002: Create psychologists table + auth trigger + RLS
-- D-03: UUID PK via gen_random_uuid()
-- D-04: One policy per operation (SELECT, UPDATE)
-- D-05: created_at/updated_at with trigger auto-update

-- ============================================================
-- 1. Create psychologists table
-- ============================================================

create table public.psychologists (
  id uuid primary key default gen_random_uuid(),
  email text unique not null,
  name text,
  phone text,
  crp text,
  specialties jsonb default '[]'::jsonb,
  bio text,
  avatar_url text,
  setup_completed boolean default false,
  settings jsonb default '{}'::jsonb,
  subscription jsonb default '{}'::jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- ============================================================
-- 2. Attach auth trigger (function handle_new_user from 00001)
-- ============================================================

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();

-- ============================================================
-- 3. Attach updated_at trigger (function handle_updated_at from 00001)
-- ============================================================

create trigger on_psychologists_updated
  before update on public.psychologists
  for each row execute procedure public.handle_updated_at();

-- ============================================================
-- 4. RLS: Enable + Policies
-- ============================================================

alter table public.psychologists enable row level security;

-- SELECT: user can only view their own psychologist record
create policy "Users can view own psychologist"
  on public.psychologists for select
  using (id = auth.uid());

-- UPDATE: user can only update their own psychologist record
-- USING checks old row, WITH CHECK validates new row (Pitfall 2 mitigation)
create policy "Users can update own psychologist"
  on public.psychologists for update
  using (id = auth.uid())
  with check (id = auth.uid());
