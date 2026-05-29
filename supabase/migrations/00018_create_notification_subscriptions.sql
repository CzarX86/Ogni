-- Migration 00018: Create notification_subscriptions table
-- Supports Web Push subscription management for invitation fallback delivery
-- Migrated from Firebase Firestore collection "notification_subscriptions"

-- ============================================================
-- 1. Create notification_subscriptions table
-- ============================================================

create table public.notification_subscriptions (
  id text primary key,
  type text not null default 'webpush',
  invitation_id uuid references public.invitations(id) on delete cascade,
  invitation_token text,
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  endpoint text not null,
  subscription jsonb not null,
  active boolean default true,
  deactivated_reason text,
  deactivated_at timestamptz,
  created_at timestamptz default now(),
  updated_at timestamptz default now(),
  last_seen_at timestamptz,
  last_sent_at timestamptz
);

-- ============================================================
-- 2. Indexes for common query patterns
-- ============================================================

create index idx_notification_subscriptions_invitation_id on public.notification_subscriptions(invitation_id);
create index idx_notification_subscriptions_invitation_token on public.notification_subscriptions(invitation_token);
create index idx_notification_subscriptions_psychologist_id on public.notification_subscriptions(psychologist_id);
create index idx_notification_subscriptions_active on public.notification_subscriptions(active);

-- ============================================================
-- 3. Attach updated_at trigger
-- ============================================================

create trigger on_notification_subscriptions_updated
  before update on public.notification_subscriptions
  for each row execute procedure public.handle_updated_at();

-- ============================================================
-- 4. RLS: Enable + Policies
-- ============================================================

alter table public.notification_subscriptions enable row level security;

create policy "Users can view own notification subscriptions"
  on public.notification_subscriptions for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own notification subscriptions"
  on public.notification_subscriptions for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own notification subscriptions"
  on public.notification_subscriptions for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own notification subscriptions"
  on public.notification_subscriptions for delete
  using (psychologist_id = auth.uid());
