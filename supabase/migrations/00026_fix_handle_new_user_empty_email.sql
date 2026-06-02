-- Migration 00026: Fix handle_new_user — convert empty string email to NULL
-- Bug: Users authenticating via WhatsApp (phone-only) have no email in auth.users.
-- Migration 00025 already made psychologists.email nullable and uses coalesce(new.email, '')
-- to avoid NULL violations. However, the empty string '' fails Pydantic EmailStr validation
-- downstream (GET /psychologists/me returns 500).
--
-- Fix: Use nullif() to convert the empty-string fallback back to NULL so the
-- Psychologist Pydantic model receives None instead of ''.
--
-- This migration is the DB-level layer of a 3-layer fix:
--   Layer 1 (model): field_validator in Psychologist schema converts '' -> None
--   Layer 2 (API): sanitize helper in psychologists.py normalizes '' -> None
--   Layer 3 (DB): trigger stores NULL instead of '' for missing emails

create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = ''
as $$
begin
  insert into public.psychologists (id, email, name)
  values (
    new.id,
    nullif(coalesce(new.email, ''), ''),
    coalesce(new.raw_user_meta_data ->> 'name', '')
  );
  return new;
end;
$$;
