-- Migration 00028: Harden RLS on cross-tenant configuration tables
-- Context: These tables are managed exclusively by the backend (service_role).
-- Frontend reads via anon key but NEVER writes directly.
-- This migration drops INSERT/UPDATE/DELETE policies for anon role,
-- keeping only SELECT. Backend service_role bypasses RLS entirely.
--
-- Tables affected:
--   billing_matrix      — admin-managed billing rules per plan
--   ai_pricing          — AI model input/output pricing
--   prompt_definitions  — AI prompt templates
--   prompt_overrides    — per-prompt template customizations
--   prompt_model_overrides — per-prompt model assignments
--   onboarding_faq      — onboarding content
--   orb_branding        — white-label config per psychologist
--   accountant_profiles — accountant portal profiles
--   accountant_leads    — accountant lead registry

-- ============================================================
-- billing_matrix
-- ============================================================
drop policy if exists "Users can insert billing_matrix" on public.billing_matrix;
drop policy if exists "Users can update billing_matrix" on public.billing_matrix;
drop policy if exists "Users can delete billing_matrix" on public.billing_matrix;

-- ============================================================
-- ai_pricing
-- ============================================================
drop policy if exists "Users can insert AI pricing" on public.ai_pricing;
drop policy if exists "Users can update AI pricing" on public.ai_pricing;
drop policy if exists "Users can delete AI pricing" on public.ai_pricing;

-- ============================================================
-- prompt_definitions
-- ============================================================
drop policy if exists "Users can insert prompt definitions" on public.prompt_definitions;
drop policy if exists "Users can update prompt definitions" on public.prompt_definitions;
drop policy if exists "Users can delete prompt definitions" on public.prompt_definitions;

-- ============================================================
-- prompt_overrides
-- ============================================================
drop policy if exists "Users can insert prompt overrides" on public.prompt_overrides;
drop policy if exists "Users can update prompt overrides" on public.prompt_overrides;
drop policy if exists "Users can delete prompt overrides" on public.prompt_overrides;

-- ============================================================
-- prompt_model_overrides
-- ============================================================
drop policy if exists "Users can insert prompt model overrides" on public.prompt_model_overrides;
drop policy if exists "Users can update prompt model overrides" on public.prompt_model_overrides;
drop policy if exists "Users can delete prompt model overrides" on public.prompt_model_overrides;

-- ============================================================
-- onboarding_faq
-- ============================================================
drop policy if exists "Users can insert onboarding FAQ" on public.onboarding_faq;
drop policy if exists "Users can update onboarding FAQ" on public.onboarding_faq;
drop policy if exists "Users can delete onboarding FAQ" on public.onboarding_faq;

-- ============================================================
-- orb_branding — keep per-psychologist RLS, just remove write access for anon
-- ============================================================
drop policy if exists "Users can insert orb branding" on public.orb_branding;
drop policy if exists "Users can update orb branding" on public.orb_branding;
drop policy if exists "Users can delete orb branding" on public.orb_branding;

-- ============================================================
-- accountant_profiles
-- ============================================================
drop policy if exists "Users can insert accountant profiles" on public.accountant_profiles;
drop policy if exists "Users can update accountant profiles" on public.accountant_profiles;
drop policy if exists "Users can delete accountant profiles" on public.accountant_profiles;

-- ============================================================
-- accountant_leads
-- ============================================================
drop policy if exists "Users can insert accountant leads" on public.accountant_leads;
drop policy if exists "Users can update accountant leads" on public.accountant_leads;
drop policy if exists "Users can delete accountant leads" on public.accountant_leads;
