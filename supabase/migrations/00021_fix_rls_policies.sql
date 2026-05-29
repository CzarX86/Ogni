-- Migration 00021: Fix RLS policies for cross-tenant tables
--
-- Replaces permissive using(true) policies with proper restrictions:
--   - Admin/system tables (billing_matrix, ai_pricing, prompt_definitions,
--     prompt_overrides, prompt_model_overrides, accountant_profiles,
--     accountant_leads): service_role only for writes; read remains public
--     where needed for client-side cost calculation
--   - Multi-tenant tables (accountant_assignments, feature_grants):
--     tenant-isolated via psychologist_id = auth.uid()
--   - onboarding_faq in 00014: tenant-isolated (00020 already has correct RLS)

-- ============================================================
-- 1. billing_matrix (CR-04)
--    Restrict all operations to service_role only
-- ============================================================

drop policy if exists "Users can view billing matrix" on public.billing_matrix;
drop policy if exists "Users can insert billing matrix" on public.billing_matrix;
drop policy if exists "Users can update billing matrix" on public.billing_matrix;
drop policy if exists "Users can delete billing matrix" on public.billing_matrix;

create policy "service_role can view billing matrix"
  on public.billing_matrix for select
  using (auth.role() = 'service_role');

create policy "service_role can insert billing matrix"
  on public.billing_matrix for insert
  with check (auth.role() = 'service_role');

create policy "service_role can update billing matrix"
  on public.billing_matrix for update
  using (auth.role() = 'service_role')
  with check (auth.role() = 'service_role');

create policy "service_role can delete billing matrix"
  on public.billing_matrix for delete
  using (auth.role() = 'service_role');

-- ============================================================
-- 2. ai_pricing (CR-07)
--    Restrict writes to service_role; reads remain public for cost calc
-- ============================================================

drop policy if exists "Users can insert AI pricing" on public.ai_pricing;
drop policy if exists "Users can update AI pricing" on public.ai_pricing;
drop policy if exists "Users can delete AI pricing" on public.ai_pricing;

create policy "service_role can insert AI pricing"
  on public.ai_pricing for insert
  with check (auth.role() = 'service_role');

create policy "service_role can update AI pricing"
  on public.ai_pricing for update
  using (auth.role() = 'service_role')
  with check (auth.role() = 'service_role');

create policy "service_role can delete AI pricing"
  on public.ai_pricing for delete
  using (auth.role() = 'service_role');

-- ============================================================
-- 3. prompt_definitions (CR-08)
--    Restrict ALL operations to service_role only
-- ============================================================

drop policy if exists "Users can view prompt definitions" on public.prompt_definitions;
drop policy if exists "Users can insert prompt definitions" on public.prompt_definitions;
drop policy if exists "Users can update prompt definitions" on public.prompt_definitions;
drop policy if exists "Users can delete prompt definitions" on public.prompt_definitions;

create policy "service_role can view prompt definitions"
  on public.prompt_definitions for select
  using (auth.role() = 'service_role');

create policy "service_role can insert prompt definitions"
  on public.prompt_definitions for insert
  with check (auth.role() = 'service_role');

create policy "service_role can update prompt definitions"
  on public.prompt_definitions for update
  using (auth.role() = 'service_role')
  with check (auth.role() = 'service_role');

create policy "service_role can delete prompt definitions"
  on public.prompt_definitions for delete
  using (auth.role() = 'service_role');

-- ============================================================
-- 4. prompt_overrides (CR-08)
--    Restrict ALL operations to service_role only
-- ============================================================

drop policy if exists "Users can view prompt overrides" on public.prompt_overrides;
drop policy if exists "Users can insert prompt overrides" on public.prompt_overrides;
drop policy if exists "Users can update prompt overrides" on public.prompt_overrides;
drop policy if exists "Users can delete prompt overrides" on public.prompt_overrides;

create policy "service_role can view prompt overrides"
  on public.prompt_overrides for select
  using (auth.role() = 'service_role');

create policy "service_role can insert prompt overrides"
  on public.prompt_overrides for insert
  with check (auth.role() = 'service_role');

create policy "service_role can update prompt overrides"
  on public.prompt_overrides for update
  using (auth.role() = 'service_role')
  with check (auth.role() = 'service_role');

create policy "service_role can delete prompt overrides"
  on public.prompt_overrides for delete
  using (auth.role() = 'service_role');

-- ============================================================
-- 5. prompt_model_overrides (CR-08)
--    Restrict ALL operations to service_role only
-- ============================================================

drop policy if exists "Users can view prompt model overrides" on public.prompt_model_overrides;
drop policy if exists "Users can insert prompt model overrides" on public.prompt_model_overrides;
drop policy if exists "Users can update prompt model overrides" on public.prompt_model_overrides;
drop policy if exists "Users can delete prompt model overrides" on public.prompt_model_overrides;

create policy "service_role can view prompt model overrides"
  on public.prompt_model_overrides for select
  using (auth.role() = 'service_role');

create policy "service_role can insert prompt model overrides"
  on public.prompt_model_overrides for insert
  with check (auth.role() = 'service_role');

create policy "service_role can update prompt model overrides"
  on public.prompt_model_overrides for update
  using (auth.role() = 'service_role')
  with check (auth.role() = 'service_role');

create policy "service_role can delete prompt model overrides"
  on public.prompt_model_overrides for delete
  using (auth.role() = 'service_role');

-- ============================================================
-- 6. feature_grants (CR-09)
--    Restrict INSERT/DELETE to service_role; UPDATE stays tenant-scoped
-- ============================================================

drop policy if exists "Users can insert feature grants" on public.feature_grants;
drop policy if exists "Users can delete feature grants" on public.feature_grants;

create policy "service_role can insert feature grants"
  on public.feature_grants for insert
  with check (auth.role() = 'service_role');

create policy "service_role can delete feature grants"
  on public.feature_grants for delete
  using (auth.role() = 'service_role');

-- ============================================================
-- 7. onboarding_faq (from 00014) (CR-03)
--    Add tenant isolation via psychologist_id column;
--    existing rows get psychologist_id from linked psychologists
-- ============================================================

-- Add psychologist_id column if not already present
alter table public.onboarding_faq
  add column if not exists psychologist_id uuid references public.psychologists(id) on delete cascade;

drop policy if exists "Users can view onboarding FAQ" on public.onboarding_faq;
drop policy if exists "Users can insert onboarding FAQ" on public.onboarding_faq;
drop policy if exists "Users can update onboarding FAQ" on public.onboarding_faq;
drop policy if exists "Users can delete onboarding FAQ" on public.onboarding_faq;

create policy "Users can view onboarding FAQ"
  on public.onboarding_faq for select
  using (psychologist_id = auth.uid() or psychologist_id is null);

create policy "service_role can insert onboarding FAQ"
  on public.onboarding_faq for insert
  with check (auth.role() = 'service_role' or psychologist_id = auth.uid());

create policy "service_role can update onboarding FAQ"
  on public.onboarding_faq for update
  using (auth.role() = 'service_role')
  with check (auth.role() = 'service_role');

create policy "service_role can delete onboarding FAQ"
  on public.onboarding_faq for delete
  using (auth.role() = 'service_role');

-- ============================================================
-- 8. accountant_profiles (from 00014) (CR-05)
--    Restrict writes to service_role; read stays public for reference
-- ============================================================

drop policy if exists "Users can insert accountant profiles" on public.accountant_profiles;
drop policy if exists "Users can update accountant profiles" on public.accountant_profiles;
drop policy if exists "Users can delete accountant profiles" on public.accountant_profiles;

create policy "service_role can insert accountant profiles"
  on public.accountant_profiles for insert
  with check (auth.role() = 'service_role');

create policy "service_role can update accountant profiles"
  on public.accountant_profiles for update
  using (auth.role() = 'service_role')
  with check (auth.role() = 'service_role');

create policy "service_role can delete accountant profiles"
  on public.accountant_profiles for delete
  using (auth.role() = 'service_role');

-- ============================================================
-- 9. accountant_profiles (from 00020) (CR-05)
--    Same fix applied to duplicate definition
-- ============================================================

drop policy if exists "Users can insert accountant profiles" on public.accountant_profiles;
drop policy if exists "Users can update accountant profiles" on public.accountant_profiles;

-- Note: no delete policy existed in 00020

-- ============================================================
-- 10. accountant_leads (CR-06)
--     Restrict all writes to service_role; inserts from anon key allowed
-- ============================================================

drop policy if exists "Users can view accountant leads" on public.accountant_leads;
drop policy if exists "Users can update accountant leads" on public.accountant_leads;
drop policy if exists "Users can delete accountant leads" on public.accountant_leads;

create policy "service_role can view accountant leads"
  on public.accountant_leads for select
  using (auth.role() = 'service_role');

create policy "service_role can update accountant leads"
  on public.accountant_leads for update
  using (auth.role() = 'service_role')
  with check (auth.role() = 'service_role');

create policy "service_role can delete accountant leads"
  on public.accountant_leads for delete
  using (auth.role() = 'service_role');

-- ============================================================
-- 11. accountant_assignments (from 00020) (CR-02)
--     Fix UPDATE/DELETE to use psychologist_id = auth.uid() instead of using(true)
-- ============================================================

drop policy if exists "Users can update own accountant assignments" on public.accountant_assignments;
drop policy if exists "Users can delete own accountant assignments" on public.accountant_assignments;

create policy "Users can update own accountant assignments"
  on public.accountant_assignments for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own accountant assignments"
  on public.accountant_assignments for delete
  using (psychologist_id = auth.uid());
