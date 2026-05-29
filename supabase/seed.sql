-- seed.sql: Run after all migrations are applied.
-- Execute via: psql -h localhost -p 54322 -U postgres -d postgres -f supabase/seed.sql
--
-- Creates test users (psychologists) for local development.
-- Inbucket/Mailpit captures verification emails sent to these addresses.
--
-- NOTE: Hardcoded UUIDs below were chosen manually and will NOT match
-- auth.users UUIDs created via the handle_new_user trigger (which takes
-- its UUID from the auth.users row). These seeds are intended for direct
-- DB queries without RLS auth context. In local development where auth
-- integration is needed, create auth.users first and use the resulting
-- UUIDs in the psychologists insert, or use gen_random_uuid() here and
-- ensure auth.users rows use matching IDs.

-- Test psychologist 1: Psicologa Maria
insert into public.psychologists (id, email, name)
values (
  'a0000000-0000-4000-8000-000000000001',
  'maria.silva@example.com',
  'Maria Silva'
);

-- Test psychologist 2: Psicologa Ana
insert into public.psychologists (id, email, name)
values (
  'a0000000-0000-4000-8000-000000000002',
  'ana.oliveira@example.com',
  'Ana Oliveira'
);
