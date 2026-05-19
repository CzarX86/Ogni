-- Migration 00001: Initial schema setup
-- Extensions: pgcrypto, pgmq
-- Functions: handle_updated_at(), handle_new_user()

-- ============================================================
-- 1. Extensions
-- ============================================================

-- pgcrypto: required for gen_random_uuid() (D-03)
create extension if not exists pgcrypto;

-- pgmq: required for async processing queues (ASAAS webhooks, WhatsApp, retries) (INF-04)
create extension if not exists pgmq;

-- ============================================================
-- 2. Functions
-- ============================================================

-- handle_updated_at(): auto-update updated_at on row modification (D-05)
create or replace function public.handle_updated_at()
returns trigger
language plpgsql
security definer set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

-- handle_new_user(): auto-create psychologist row on auth.users signup
-- Trigger will be attached when psychologists table is created (plan 01-02)
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = ''
as $$
begin
  insert into public.psychologists (id, email, name)
  values (new.id, new.email, coalesce(new.raw_user_meta_data ->> 'name', ''));
  return new;
end;
$$;
