-- Migration 00017: Create clinic_notifications table
-- SUP-01: Supervision workflow notifications
-- General notification system for in-app alerts

-- ============================================================
-- 1. Create clinic_notifications table
-- ============================================================

create table public.clinic_notifications (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  type text not null,
  title text not null,
  body text,
  data jsonb,
  read boolean default false,
  created_at timestamptz default now()
);

-- ============================================================
-- 2. Indexes for tenant isolation and common queries
-- ============================================================

create index idx_clinic_notifications_psychologist_id on public.clinic_notifications(psychologist_id);
create index idx_clinic_notifications_type on public.clinic_notifications(type);
create index idx_clinic_notifications_read on public.clinic_notifications(read);
create index idx_clinic_notifications_created_at on public.clinic_notifications(created_at);

-- ============================================================
-- 3. RLS: Enable + Policies
-- ============================================================

alter table public.clinic_notifications enable row level security;

create policy "Users can view own notifications"
  on public.clinic_notifications for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own notifications"
  on public.clinic_notifications for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own notifications"
  on public.clinic_notifications for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own notifications"
  on public.clinic_notifications for delete
  using (psychologist_id = auth.uid());
