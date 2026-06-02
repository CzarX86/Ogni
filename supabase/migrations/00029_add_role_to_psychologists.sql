-- Migration 00029: Add role column to psychologists table
-- Enables database-driven role resolution for the auth system.
--
-- Dependencies: 00002 (psychologists table), 00001 (handle_new_user function)

-- 1. Add role column with default
ALTER TABLE public.psychologists
  ADD COLUMN IF NOT EXISTS role TEXT NOT NULL DEFAULT 'psychologist';

-- 2. Update handle_new_user trigger to include role from app_metadata
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER SET search_path = ''
AS $$
BEGIN
  INSERT INTO public.psychologists (id, email, name, role)
  VALUES (
    new.id,
    nullif(COALESCE(new.email, ''), ''),
    COALESCE(new.raw_user_meta_data ->> 'name', ''),
    COALESCE(new.raw_app_meta_data ->> 'role', 'psychologist')
  );
  RETURN new;
END;
$$;

-- 3. Set existing owner emails to 'owner' role
UPDATE public.psychologists
SET role = 'owner'
WHERE email IN ('julio.cezar777@gmail.com', 'admin@psicosecretary.com')
  AND role <> 'owner';

-- 4. Create public.is_owner() helper for RLS policies
CREATE OR REPLACE FUNCTION public.is_owner()
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
AS $$
  SELECT EXISTS (
    SELECT 1 FROM public.psychologists
    WHERE id = auth.uid() AND role = 'owner'
  );
$$;
