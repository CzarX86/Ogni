-- Migration 00029: Consolidate phone identities for unified auth
-- Enforces unique phone constraint and adds lookup indexes for
-- the unified email+WhatsApp single-UID auth system.
--
-- Dependencies: 00028 (role column), auth_phone_identities table

-- 1. Remove duplicate phone identities (keep most recent by last_login_at)
DELETE FROM public.auth_phone_identities a
USING public.auth_phone_identities b
WHERE a.phone = b.phone
  AND (
    a.last_login_at < b.last_login_at
    OR (a.last_login_at IS NULL AND b.last_login_at IS NOT NULL)
    OR (a.last_login_at = b.last_login_at AND a.identity_id < b.identity_id)
  );

-- 2. Add unique constraint on phone (one phone = one UID)
ALTER TABLE public.auth_phone_identities
  ADD CONSTRAINT unique_phone_identity UNIQUE (phone);

-- 3. Index for phone lookup by UID (verify-code flow)
CREATE INDEX IF NOT EXISTS idx_phone_identities_uid
  ON public.auth_phone_identities (uid);

-- 4. Index for email lookup on psychologists (check-availability)
CREATE INDEX IF NOT EXISTS idx_psychologists_email_lookup
  ON public.psychologists (email) WHERE email IS NOT NULL;
