-- Migration 00013: Create supervision tables
-- SUP-01: Clinical supervision between psychologists
-- Tables: supervision_profiles, supervision_requests, supervision_sessions,
--   supervision_events, clinic_notifications
--
-- Multi-entity state machine: profile CRUD, request lifecycle (pending/accepted/rejected/completed),
--   session management, event logging

-- ============================================================
-- 1. Create supervision_profiles table
-- ============================================================

create table public.supervision_profiles (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  bio text,
  specialties text[],
  experience_years int,
  is_active boolean default true,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_supervision_profiles_psychologist_id on public.supervision_profiles(psychologist_id);
create index idx_supervision_profiles_is_active on public.supervision_profiles(is_active);

create trigger on_supervision_profiles_updated
  before update on public.supervision_profiles
  for each row execute procedure public.handle_updated_at();

alter table public.supervision_profiles enable row level security;

create policy "Users can view supervision profiles"
  on public.supervision_profiles for select
  using (true);

create policy "Users can insert own supervision profile"
  on public.supervision_profiles for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own supervision profile"
  on public.supervision_profiles for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own supervision profile"
  on public.supervision_profiles for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 2. Create supervision_requests table
-- ============================================================

create table public.supervision_requests (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  supervisor_id uuid not null references public.supervision_profiles(id) on delete cascade,
  status text default 'pending',
  message text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_supervision_requests_psychologist_id on public.supervision_requests(psychologist_id);
create index idx_supervision_requests_supervisor_id on public.supervision_requests(supervisor_id);
create index idx_supervision_requests_status on public.supervision_requests(status);

create trigger on_supervision_requests_updated
  before update on public.supervision_requests
  for each row execute procedure public.handle_updated_at();

alter table public.supervision_requests enable row level security;

create policy "Users can view own supervision requests"
  on public.supervision_requests for select
  using (psychologist_id = auth.uid());

create policy "Supervisors can view assigned requests"
  on public.supervision_requests for select
  using (
    exists (
      select 1 from public.supervision_profiles
      where id = supervisor_id
        and psychologist_id = auth.uid()
    )
  );

create policy "Users can insert own supervision requests"
  on public.supervision_requests for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own supervision requests"
  on public.supervision_requests for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Supervisors can update assigned requests"
  on public.supervision_requests for update
  using (
    exists (
      select 1 from public.supervision_profiles
      where id = supervisor_id
        and psychologist_id = auth.uid()
    )
  )
  with check (
    exists (
      select 1 from public.supervision_profiles
      where id = supervisor_id
        and psychologist_id = auth.uid()
    )
  );

create policy "Users can delete own supervision requests"
  on public.supervision_requests for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 3. Create supervision_sessions table
-- ============================================================

create table public.supervision_sessions (
  id uuid primary key default gen_random_uuid(),
  request_id uuid references public.supervision_requests(id) on delete set null,
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  supervisor_id uuid not null references public.supervision_profiles(id) on delete cascade,
  scheduled_at timestamptz,
  status text,
  notes text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_supervision_sessions_psychologist_id on public.supervision_sessions(psychologist_id);
create index idx_supervision_sessions_supervisor_id on public.supervision_sessions(supervisor_id);
create index idx_supervision_sessions_request_id on public.supervision_sessions(request_id);
create index idx_supervision_sessions_scheduled_at on public.supervision_sessions(scheduled_at);

create trigger on_supervision_sessions_updated
  before update on public.supervision_sessions
  for each row execute procedure public.handle_updated_at();

alter table public.supervision_sessions enable row level security;

create policy "Users can view own supervision sessions"
  on public.supervision_sessions for select
  using (psychologist_id = auth.uid());

create policy "Supervisors can view assigned sessions"
  on public.supervision_sessions for select
  using (
    exists (
      select 1 from public.supervision_profiles
      where id = supervisor_id
        and psychologist_id = auth.uid()
    )
  );

create policy "Users can insert own supervision sessions"
  on public.supervision_sessions for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own supervision sessions"
  on public.supervision_sessions for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Supervisors can update assigned sessions"
  on public.supervision_sessions for update
  using (
    exists (
      select 1 from public.supervision_profiles
      where id = supervisor_id
        and psychologist_id = auth.uid()
    )
  )
  with check (
    exists (
      select 1 from public.supervision_profiles
      where id = supervisor_id
        and psychologist_id = auth.uid()
    )
  );

create policy "Users can delete own supervision sessions"
  on public.supervision_sessions for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 4. Create supervision_events table
-- ============================================================

create table public.supervision_events (
  id uuid primary key default gen_random_uuid(),
  session_id uuid references public.supervision_sessions(id) on delete cascade,
  event_type text not null,
  description text,
  created_at timestamptz default now()
);

create index idx_supervision_events_session_id on public.supervision_events(session_id);
create index idx_supervision_events_event_type on public.supervision_events(event_type);

alter table public.supervision_events enable row level security;

create policy "Users can view supervision events"
  on public.supervision_events for select
  using (
    exists (
      select 1 from public.supervision_sessions s
      where s.id = session_id
        and (
          s.psychologist_id = auth.uid()
          or exists (
            select 1 from public.supervision_profiles sp
            where sp.id = s.supervisor_id
              and sp.psychologist_id = auth.uid()
          )
        )
    )
  );

create policy "Users can insert supervision events"
  on public.supervision_events for insert
  with check (
    exists (
      select 1 from public.supervision_sessions s
      where s.id = session_id
        and (
          s.psychologist_id = auth.uid()
          or exists (
            select 1 from public.supervision_profiles sp
            where sp.id = s.supervisor_id
              and sp.psychologist_id = auth.uid()
          )
        )
    )
  );

create policy "Users can delete supervision events"
  on public.supervision_events for delete
  using (
    exists (
      select 1 from public.supervision_sessions s
      where s.id = session_id
        and (
          s.psychologist_id = auth.uid()
          or exists (
            select 1 from public.supervision_profiles sp
            where sp.id = s.supervisor_id
              and sp.psychologist_id = auth.uid()
          )
        )
    )
  );
