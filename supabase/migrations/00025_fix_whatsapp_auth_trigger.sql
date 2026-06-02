-- Migration 00025: Fix WhatsApp auth — handle_new_user() must accept NULL email
-- Bug: WhatsApp users have no email. The trigger on_auth_user_created calls
-- handle_new_user() which INSERTs into psychologists.email (NOT NULL) with new.email = NULL.
-- This reverts the transaction -> GoTrue returns 500 -> cascade failure.
--
-- Fix:
--   1. Allow psychologists.email to be NULL (UNIQUE constraint remains; PG treats NULLs as distinct)
--   2. Update handle_new_user() to use COALESCE for email
--   3. Add find_user_by_phone() RPC for the backend fallback (replaces broken schema("auth") query)

-- 1. Drop NOT NULL on psychologists.email
alter table public.psychologists alter column email drop not null;

-- 2. Update handle_new_user() to tolerate NULL email (WhatsApp signups)
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = ''
as $$
begin
  insert into public.psychologists (id, email, name)
  values (
    new.id,
    coalesce(new.email, ''),
    coalesce(new.raw_user_meta_data ->> 'name', '')
  );
  return new;
end;
$$;

-- 3. RPC for backend to find user UUID by phone (avoids schema("auth") PostgREST 406)
create or replace function public.find_user_by_phone(phone_number text)
returns table (user_id uuid)
language sql
security definer set search_path = ''
as $$
  select id from auth.users where phone = phone_number limit 1;
$$;
