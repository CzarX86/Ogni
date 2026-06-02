-- Migration 00020: Create tables to replace Firebase/Firestore collections
-- Migrated from Firebase Firestore collections:
--   auth_phone_otps, auth_phone_identities, tenant_configs,
--   onboarding_faq (extends 00014), ai_action_events, accountant_assignments,
--   system_health, accountant_profiles (extends 00014)

-- ============================================================
-- 1. Create auth_phone_otps table (WhatsApp OTP codes)
--    Replaces Firestore: auth_phone_otps
-- ============================================================

create table public.auth_phone_otps (
  id uuid primary key default gen_random_uuid(),
  phone text not null,
  purpose text default 'login',
  code_hash text not null,
  attempts int default 0,
  max_attempts int default 5,
  used boolean default false,
  active boolean default true,
  invalidation_reason text,
  invalidated_at timestamptz,
  expires_at timestamptz not null,
  delivery_status text default 'pending',
  dispatch_message_id text,
  delivery_error text,
  delivery_provider_error text,
  delivery_provider_status text,
  sent_at timestamptz,
  used_at timestamptz,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_auth_phone_otps_phone on public.auth_phone_otps(phone);
create index idx_auth_phone_otps_purpose on public.auth_phone_otps(purpose);
create index idx_auth_phone_otps_active on public.auth_phone_otps(active);
create index idx_auth_phone_otps_expires_at on public.auth_phone_otps(expires_at);
create index idx_auth_phone_otps_created_at on public.auth_phone_otps(created_at);

-- ============================================================
-- 2. Create auth_phone_identities table
--    Replaces Firestore: auth_phone_identities
-- ============================================================

create table public.auth_phone_identities (
  id uuid primary key default gen_random_uuid(),
  identity_id text,
  uid text not null,
  phone text not null,
  provider text default 'whatsapp_otp',
  last_login_at timestamptz,
  verified_at timestamptz,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_auth_phone_identities_uid on public.auth_phone_identities(uid);
create index idx_auth_phone_identities_phone on public.auth_phone_identities(phone);
create index idx_auth_phone_identities_identity_id on public.auth_phone_identities(identity_id);

-- ============================================================
-- 3. Create tenant_configs table (AI agent configurations)
--    Replaces Firestore: tenant_configs
-- ============================================================

create table public.tenant_configs (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  custom_instructions text,
  enabled_tools jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_tenant_configs_psychologist_id on public.tenant_configs(psychologist_id);

alter table public.tenant_configs enable row level security;

create policy "Users can view own tenant configs"
  on public.tenant_configs for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own tenant configs"
  on public.tenant_configs for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own tenant configs"
  on public.tenant_configs for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own tenant configs"
  on public.tenant_configs for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 4. Extend onboarding_faq table (created in 00014)
--    Adds columns from the Firestore migration that 00014 did not include.
-- ============================================================

alter table public.onboarding_faq
  add column if not exists psychologist_id uuid references public.psychologists(id) on delete cascade;
alter table public.onboarding_faq
  add column if not exists question text;
alter table public.onboarding_faq
  add column if not exists answer text;
alter table public.onboarding_faq
  add column if not exists aliases jsonb default '[]'::jsonb;
alter table public.onboarding_faq
  add column if not exists "order" int default 0;
alter table public.onboarding_faq
  add column if not exists status text default 'active';
alter table public.onboarding_faq
  add column if not exists archived boolean default false;

-- Rename 00014's title/content to question/answer for consistency
update public.onboarding_faq set question = title where question is null and title is not null;
update public.onboarding_faq set answer = content where answer is null and content is not null;

-- Drop 00014 columns that have been superseded
alter table public.onboarding_faq drop column if exists title;
alter table public.onboarding_faq drop column if exists content;
alter table public.onboarding_faq drop column if exists is_archived;

create index if not exists idx_onboarding_faq_psychologist_id on public.onboarding_faq(psychologist_id);
create index if not exists idx_onboarding_faq_status on public.onboarding_faq(status);

alter table public.onboarding_faq enable row level security;

create policy "Users can view own onboarding faq"
  on public.onboarding_faq for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own onboarding faq"
  on public.onboarding_faq for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own onboarding faq"
  on public.onboarding_faq for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own onboarding faq"
  on public.onboarding_faq for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 5. Create ai_action_events table
--    Replaces Firestore: ai_action_events
-- ============================================================

create table public.ai_action_events (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  action_type text,
  data jsonb,
  timestamp timestamptz default now(),
  source text,
  created_at timestamptz default now()
);

create index idx_ai_action_events_psychologist_id on public.ai_action_events(psychologist_id);
create index idx_ai_action_events_timestamp on public.ai_action_events(timestamp);

alter table public.ai_action_events enable row level security;

create policy "Users can view own ai action events"
  on public.ai_action_events for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own ai action events"
  on public.ai_action_events for insert
  with check (psychologist_id = auth.uid());

-- ============================================================
-- 6. Create accountant_assignments table
--    Replaces Firestore: accountant_assignments
-- ============================================================

create table public.accountant_assignments (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  accountant_uid text,
  accountant_email text,
  billing_model text,
  billing_cycle text,
  amount numeric(12,2),
  currency text default 'BRL',
  payment_mode text,
  additional_services jsonb,
  status text default 'active',
  notes text,
  created_at timestamptz default now(),
  updated_at timestamptz default now(),
  ended_at timestamptz
);

create index idx_accountant_assignments_psychologist_id on public.accountant_assignments(psychologist_id);
create index idx_accountant_assignments_status on public.accountant_assignments(status);

alter table public.accountant_assignments enable row level security;

create policy "Users can view own accountant assignments"
  on public.accountant_assignments for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own accountant assignments"
  on public.accountant_assignments for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own accountant assignments"
  on public.accountant_assignments for update
  using (true)
  with check (true);

create policy "Users can delete own accountant assignments"
  on public.accountant_assignments for delete
  using (true);

-- ============================================================
-- 7. Create system_health table
--    Replaces Firestore: system_health
-- ============================================================

create table public.system_health (
  id uuid primary key default gen_random_uuid(),
  health_key text unique not null,
  status text,
  details jsonb,
  error text,
  human_error text,
  last_check timestamptz,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_system_health_key on public.system_health(health_key);

-- ============================================================
-- 8. Extend accountant_profiles table (created in 00014)
--    Adds columns from the Firestore migration that 00014 did not include.
--    RLS policies are fixed in migration 00021.
-- ============================================================

alter table public.accountant_profiles
  add column if not exists uid text unique;
alter table public.accountant_profiles
  add column if not exists display_name text;

-- Rename 00014's name to display_name for consistency where name is used as display_name
update public.accountant_profiles set display_name = name where display_name is null and name is not null;

alter table public.accountant_profiles enable row level security;

drop policy if exists "Users can view accountant profiles" on public.accountant_profiles;
create policy "Users can view accountant profiles"
  on public.accountant_profiles for select
  using (true);

drop policy if exists "Users can insert accountant profiles" on public.accountant_profiles;
create policy "Users can insert accountant profiles"
  on public.accountant_profiles for insert
  with check (true);

drop policy if exists "Users can update accountant profiles" on public.accountant_profiles;
create policy "Users can update accountant profiles"
  on public.accountant_profiles for update
  using (true)
  with check (true);

-- ============================================================
-- 9. Create billing_matrix_audit table
--    Replaces Firestore: billing_matrix_audit
-- ============================================================

create table public.billing_matrix_audit (
  id uuid primary key default gen_random_uuid(),
  version_id text,
  action text not null,
  user_id text,
  data jsonb,
  changes jsonb,
  timestamp timestamptz default now(),
  created_at timestamptz default now()
);

create index idx_billing_matrix_audit_version_id on public.billing_matrix_audit(version_id);
create index idx_billing_matrix_audit_timestamp on public.billing_matrix_audit(timestamp);

-- ============================================================
-- 10. Create patient_users table (onboarding tracking)
--     Replaces Firestore: patient_users
-- ============================================================

create table public.patient_users (
  id uuid primary key default gen_random_uuid(),
  uid text not null,
  patient_id uuid references public.patients(id) on delete cascade,
  psychologist_id uuid references public.psychologists(id) on delete cascade,
  onboarding_status text default 'pending',
  onboarding_completed_at timestamptz,
  onboarding_deferred_at timestamptz,
  created_at timestamptz default now(),
  updated_at timestamptz default now(),
  last_login_at timestamptz
);

create index idx_patient_users_uid on public.patient_users(uid);
create index idx_patient_users_patient_id on public.patient_users(patient_id);

-- ============================================================
-- 11. Add phone verification fields to invitations table
--     Replaces Firestore: patient_link_tickets
-- ============================================================

alter table public.invitations
  add column if not exists verified_phone text,
  add column if not exists verified_email text,
  add column if not exists used boolean default false,
  add column if not exists used_at timestamptz;

create index if not exists idx_invitations_used on public.invitations(used);

-- ============================================================
-- 12. Create onboarding_telemetry table
--     Replaces Firestore: onboarding_telemetry
-- ============================================================

create table public.onboarding_telemetry (
  id uuid primary key default gen_random_uuid(),
  tenant_id text,
  user_id text,
  event_name text not null,
  status text not null,
  duration_ms int not null default 0,
  step int,
  metadata jsonb default '{}'::jsonb,
  error text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_onboarding_telemetry_tenant_id on public.onboarding_telemetry(tenant_id);
create index idx_onboarding_telemetry_event_name on public.onboarding_telemetry(event_name);
create index idx_onboarding_telemetry_created_at on public.onboarding_telemetry(created_at);

-- ============================================================
-- 13. Create assistant_task_snapshots table
--     Replaces Firestore: assistant_task_snapshots
-- ============================================================

create table public.assistant_task_snapshots (
  id text primary key,
  psychologist_id text not null,
  tasks jsonb default '[]'::jsonb,
  task_count int default 0,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_assistant_task_snapshots_psychologist_id on public.assistant_task_snapshots(psychologist_id);

-- ============================================================
-- 14. Create clinic_notifications table (Skipped: already created in migration 00017)
--     Replaces Firestore: clinic_notifications
-- ============================================================

-- create table public.clinic_notifications (
--   id uuid primary key default gen_random_uuid(),
--   tenant_id text not null,
--   title text,
--   message text,
--   type text,
--   data jsonb,
--   read boolean default false,
--   created_at timestamptz default now(),
--   updated_at timestamptz default now()
-- );

-- create index idx_clinic_notifications_tenant_id on public.clinic_notifications(tenant_id);
-- create index idx_clinic_notifications_created_at on public.clinic_notifications(created_at);
-- create index idx_clinic_notifications_read on public.clinic_notifications(read);

-- ============================================================
-- 15. Create ai_drafts table
--     Replaces Firestore: ai_drafts
-- ============================================================

create table public.ai_drafts (
  id uuid primary key default gen_random_uuid(),
  tenant_id text not null,
  patient_id text,
  draft_input text,
  raw_input_hash text,
  processed_content text,
  model text,
  llm_model_id text,
  prompt_version text,
  provider text,
  generated_content_hash text,
  status text default 'draft',
  requires_human_approval boolean default true,
  approved_by_human boolean default false,
  therapist_edits_diff jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_ai_drafts_tenant_id on public.ai_drafts(tenant_id);
create index idx_ai_drafts_status on public.ai_drafts(status);
create index idx_ai_drafts_created_at on public.ai_drafts(created_at);

-- ============================================================
-- 16. Create ai_followup_batches table
--     Replaces Firestore: ai_followup_batches
-- ============================================================

create table public.ai_followup_batches (
  id uuid primary key default gen_random_uuid(),
  tenant_id text not null,
  patient_id text,
  source_text_hash text,
  created_ids jsonb default '[]'::jsonb,
  created_count int default 0,
  suggestions jsonb default '[]'::jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_ai_followup_batches_tenant_id on public.ai_followup_batches(tenant_id);
create index idx_ai_followup_batches_patient_id on public.ai_followup_batches(patient_id);

