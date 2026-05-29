-- Migration 00013: Create supervision tables
-- SUP-01: Clinical supervision between psychologists
-- Tables: supervision_profiles, supervision_requests, supervision_sessions,
--   supervision_events, supervision_messages, clinic_notifications
--
-- Multi-entity state machine: profile CRUD, request lifecycle (pending/accepted/rejected/completed),
--   session management, event logging, message threads

-- ============================================================
-- 1. Create supervision_profiles table
-- ============================================================

create table public.supervision_profiles (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  display_name text,
  crp text,
  bio text,
  bio_short text,
  specialties text[],
  approaches text[],
  audiences text[],
  languages text[] default array['pt-BR'],
  education text[],
  experiences text[],
  experience_years int,
  supervision_years int,
  modalities text[] default array['online'],
  timezone text default 'America/Sao_Paulo',
  city text,
  response_sla_hours int default 24,
  visibility_consent boolean default false,
  visibility_consent_at timestamptz,
  profile_completion_score int default 0,
  metadata jsonb default '{}',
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
  requested_modality text default 'online',
  urgency text default 'normal',
  tags text[],
  case_brief_structured jsonb,
  consent_confirmed boolean default false,
  pii_scan jsonb,
  proposed_slots timestamptz[],
  unlocked_blocked_slots jsonb default '[]',
  selected_slot timestamptz,
  session_id uuid,
  last_message_at timestamptz,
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
  requester_id uuid,
  start_time timestamptz,
  end_time timestamptz,
  modality text default 'online',
  external_meeting_link text,
  reminders jsonb default '{}',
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
  request_id uuid references public.supervision_requests(id) on delete cascade,
  session_id uuid references public.supervision_sessions(id) on delete cascade,
  event_type text not null,
  event text,
  requester_id text,
  supervisor_id text,
  description text,
  created_at timestamptz default now()
);

create index idx_supervision_events_request_id on public.supervision_events(request_id);
create index idx_supervision_events_session_id on public.supervision_events(session_id);
create index idx_supervision_events_event_type on public.supervision_events(event_type);

-- ============================================================
-- 5. Create supervision_messages table
-- ============================================================

create table public.supervision_messages (
  id uuid primary key default gen_random_uuid(),
  request_id uuid not null references public.supervision_requests(id) on delete cascade,
  author_id text not null,
  author_role text not null,
  message text not null,
  created_at timestamptz default now()
);

create index idx_supervision_messages_request_id on public.supervision_messages(request_id);
create index idx_supervision_messages_created_at on public.supervision_messages(created_at);

alter table public.supervision_messages enable row level security;

create policy "View messages for own supervision requests"
  on public.supervision_messages for select
  using (
    exists (
      select 1 from public.supervision_requests sr
      where sr.id = request_id
        and (
          sr.psychologist_id = auth.uid()
          or exists (
            select 1 from public.supervision_profiles sp
            where sp.id = sr.supervisor_id
              and sp.psychologist_id = auth.uid()
          )
        )
    )
  );

create policy "Insert messages to own supervision requests"
  on public.supervision_messages for insert
  with check (
    exists (
      select 1 from public.supervision_requests sr
      where sr.id = request_id
        and (
          sr.psychologist_id = auth.uid()
          or exists (
            select 1 from public.supervision_profiles sp
            where sp.id = sr.supervisor_id
              and sp.psychologist_id = auth.uid()
          )
        )
    )
  );

alter table public.supervision_events enable row level security;

create policy "Users can view supervision events"
  on public.supervision_events for select
  using (
    exists (
      select 1 from public.supervision_requests sr
      where sr.id = request_id
        and (
          sr.psychologist_id = auth.uid()
          or exists (
            select 1 from public.supervision_profiles sp
            where sp.id = sr.supervisor_id
              and sp.psychologist_id = auth.uid()
          )
        )
    )
    or exists (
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
    session_id is null
    or exists (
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
      select 1 from public.supervision_requests sr
      where sr.id = request_id
        and (
          sr.psychologist_id = auth.uid()
          or exists (
            select 1 from public.supervision_profiles sp
            where sp.id = sr.supervisor_id
              and sp.psychologist_id = auth.uid()
          )
        )
    )
    or exists (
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
