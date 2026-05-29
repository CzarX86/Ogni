-- Migration 00014: Create admin system tables
-- CLI-01: Contract management (billing_matrix)
-- CLI-02: Accountant portal (accountant_profiles, accountant_leads, accountant_links)
-- Supporting: ai_pricing, prompt_definitions, prompt_overrides, prompt_model_overrides,
--   feature_grants, ai_tool_calls, onboarding_faq, orb_branding
--
-- Cross-tenant tables (billing_matrix without psychologist_id, accountant_profiles,
--   accountant_leads): use service_role + minimal RLS

-- ============================================================
-- 1. Create billing_matrix table
-- ============================================================

create table public.billing_matrix (
  id uuid primary key default gen_random_uuid(),
  plan_code text not null,
  effective_from date not null,
  version int not null,
  rules jsonb,
  psychologist_id uuid references public.psychologists(id) on delete cascade,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_billing_matrix_plan_code on public.billing_matrix(plan_code);
create index idx_billing_matrix_psychologist_id on public.billing_matrix(psychologist_id);
create index idx_billing_matrix_effective_from on public.billing_matrix(effective_from);

create trigger on_billing_matrix_updated
  before update on public.billing_matrix
  for each row execute procedure public.handle_updated_at();

alter table public.billing_matrix enable row level security;

create policy "Users can view billing matrix"
  on public.billing_matrix for select
  using (true);

create policy "Users can insert billing matrix"
  on public.billing_matrix for insert
  with check (true);

create policy "Users can update billing matrix"
  on public.billing_matrix for update
  using (true)
  with check (true);

create policy "Users can delete billing matrix"
  on public.billing_matrix for delete
  using (true);

-- ============================================================
-- 2. Create ai_pricing table
-- ============================================================

create table public.ai_pricing (
  id uuid primary key default gen_random_uuid(),
  model_id text not null,
  input_price numeric(10,6) not null,
  output_price numeric(10,6) not null,
  effective_from timestamptz not null,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_ai_pricing_model_id on public.ai_pricing(model_id);

create trigger on_ai_pricing_updated
  before update on public.ai_pricing
  for each row execute procedure public.handle_updated_at();

alter table public.ai_pricing enable row level security;

create policy "Users can view AI pricing"
  on public.ai_pricing for select
  using (true);

create policy "Users can insert AI pricing"
  on public.ai_pricing for insert
  with check (true);

create policy "Users can update AI pricing"
  on public.ai_pricing for update
  using (true)
  with check (true);

create policy "Users can delete AI pricing"
  on public.ai_pricing for delete
  using (true);

-- ============================================================
-- 3. Create prompt_definitions table
-- ============================================================

create table public.prompt_definitions (
  id uuid primary key default gen_random_uuid(),
  prompt_id text not null,
  name text not null,
  template text not null,
  model_id text,
  version int not null,
  is_active boolean default true,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_prompt_definitions_prompt_id on public.prompt_definitions(prompt_id);
create index idx_prompt_definitions_is_active on public.prompt_definitions(is_active);

create trigger on_prompt_definitions_updated
  before update on public.prompt_definitions
  for each row execute procedure public.handle_updated_at();

alter table public.prompt_definitions enable row level security;

create policy "Users can view prompt definitions"
  on public.prompt_definitions for select
  using (true);

create policy "Users can insert prompt definitions"
  on public.prompt_definitions for insert
  with check (true);

create policy "Users can update prompt definitions"
  on public.prompt_definitions for update
  using (true)
  with check (true);

create policy "Users can delete prompt definitions"
  on public.prompt_definitions for delete
  using (true);

-- ============================================================
-- 4. Create prompt_overrides table
-- ============================================================

create table public.prompt_overrides (
  id uuid primary key default gen_random_uuid(),
  prompt_id text not null,
  override_template text not null,
  created_at timestamptz default now()
);

create index idx_prompt_overrides_prompt_id on public.prompt_overrides(prompt_id);

alter table public.prompt_overrides enable row level security;

create policy "Users can view prompt overrides"
  on public.prompt_overrides for select
  using (true);

create policy "Users can insert prompt overrides"
  on public.prompt_overrides for insert
  with check (true);

create policy "Users can update prompt overrides"
  on public.prompt_overrides for update
  using (true)
  with check (true);

create policy "Users can delete prompt overrides"
  on public.prompt_overrides for delete
  using (true);

-- ============================================================
-- 5. Create prompt_model_overrides table
-- ============================================================

create table public.prompt_model_overrides (
  id uuid primary key default gen_random_uuid(),
  prompt_id text not null,
  model_id text not null,
  created_at timestamptz default now()
);

create index idx_prompt_model_overrides_prompt_id on public.prompt_model_overrides(prompt_id);

alter table public.prompt_model_overrides enable row level security;

create policy "Users can view prompt model overrides"
  on public.prompt_model_overrides for select
  using (true);

create policy "Users can insert prompt model overrides"
  on public.prompt_model_overrides for insert
  with check (true);

create policy "Users can update prompt model overrides"
  on public.prompt_model_overrides for update
  using (true)
  with check (true);

create policy "Users can delete prompt model overrides"
  on public.prompt_model_overrides for delete
  using (true);

-- ============================================================
-- 6. Create feature_grants table
-- ============================================================

create table public.feature_grants (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  feature_key text not null,
  enabled boolean default false,
  limits jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_feature_grants_psychologist_id on public.feature_grants(psychologist_id);
create index idx_feature_grants_feature_key on public.feature_grants(feature_key);

create trigger on_feature_grants_updated
  before update on public.feature_grants
  for each row execute procedure public.handle_updated_at();

alter table public.feature_grants enable row level security;

create policy "Users can view own feature grants"
  on public.feature_grants for select
  using (psychologist_id = auth.uid());

create policy "Users can insert feature grants"
  on public.feature_grants for insert
  with check (true);

create policy "Users can update own feature grants"
  on public.feature_grants for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete feature grants"
  on public.feature_grants for delete
  using (true);

-- ============================================================
-- 7. Create ai_tool_calls table
-- ============================================================

create table public.ai_tool_calls (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  tool_name text not null,
  input jsonb,
  output jsonb,
  duration_ms int,
  created_at timestamptz default now()
);

create index idx_ai_tool_calls_psychologist_id on public.ai_tool_calls(psychologist_id);
create index idx_ai_tool_calls_tool_name on public.ai_tool_calls(tool_name);
create index idx_ai_tool_calls_created_at on public.ai_tool_calls(created_at);

alter table public.ai_tool_calls enable row level security;

create policy "Users can view own AI tool calls"
  on public.ai_tool_calls for select
  using (psychologist_id = auth.uid());

create policy "Users can insert AI tool calls"
  on public.ai_tool_calls for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update AI tool calls"
  on public.ai_tool_calls for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete AI tool calls"
  on public.ai_tool_calls for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 8. Create onboarding_faq table
-- ============================================================

create table public.onboarding_faq (
  id uuid primary key default gen_random_uuid(),
  step int not null,
  title text not null,
  content text not null,
  aliases text[],
  "order" int,
  is_archived boolean default false,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_onboarding_faq_step on public.onboarding_faq(step);
create index idx_onboarding_faq_order on public.onboarding_faq("order");

create trigger on_onboarding_faq_updated
  before update on public.onboarding_faq
  for each row execute procedure public.handle_updated_at();

alter table public.onboarding_faq enable row level security;

create policy "Users can view onboarding FAQ"
  on public.onboarding_faq for select
  using (true);

create policy "Users can insert onboarding FAQ"
  on public.onboarding_faq for insert
  with check (true);

create policy "Users can update onboarding FAQ"
  on public.onboarding_faq for update
  using (true)
  with check (true);

create policy "Users can delete onboarding FAQ"
  on public.onboarding_faq for delete
  using (true);

-- ============================================================
-- 9. Create orb_branding table
-- ============================================================

create table public.orb_branding (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  config jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_orb_branding_psychologist_id on public.orb_branding(psychologist_id);

create trigger on_orb_branding_updated
  before update on public.orb_branding
  for each row execute procedure public.handle_updated_at();

alter table public.orb_branding enable row level security;

create policy "Users can view own branding"
  on public.orb_branding for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own branding"
  on public.orb_branding for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own branding"
  on public.orb_branding for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own branding"
  on public.orb_branding for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 10. Create accountant_profiles table
-- ============================================================

create table public.accountant_profiles (
  id uuid primary key default gen_random_uuid(),
  uid text,
  name text,
  email text,
  phone text,
  is_active boolean default true,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_accountant_profiles_email on public.accountant_profiles(email);
create index idx_accountant_profiles_uid on public.accountant_profiles(uid);
create index idx_accountant_profiles_is_active on public.accountant_profiles(is_active);

create trigger on_accountant_profiles_updated
  before update on public.accountant_profiles
  for each row execute procedure public.handle_updated_at();

alter table public.accountant_profiles enable row level security;

create policy "Users can view accountant profiles"
  on public.accountant_profiles for select
  using (true);

create policy "Users can insert accountant profiles"
  on public.accountant_profiles for insert
  with check (true);

create policy "Users can update accountant profiles"
  on public.accountant_profiles for update
  using (true)
  with check (true);

create policy "Users can delete accountant profiles"
  on public.accountant_profiles for delete
  using (true);

-- ============================================================
-- 11. Create accountant_leads table
-- ============================================================

create table public.accountant_leads (
  id uuid primary key default gen_random_uuid(),
  name text,
  email text,
  phone text,
  status text,
  notes text,
  created_at timestamptz default now()
);

create index idx_accountant_leads_email on public.accountant_leads(email);
create index idx_accountant_leads_status on public.accountant_leads(status);

alter table public.accountant_leads enable row level security;

create policy "Users can view accountant leads"
  on public.accountant_leads for select
  using (true);

create policy "Users can insert accountant leads"
  on public.accountant_leads for insert
  with check (true);

create policy "Users can update accountant leads"
  on public.accountant_leads for update
  using (true)
  with check (true);

create policy "Users can delete accountant leads"
  on public.accountant_leads for delete
  using (true);

-- ============================================================
-- 12. Create accountant_links table
-- ============================================================

create table public.accountant_links (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  accountant_id uuid not null references public.accountant_profiles(id) on delete cascade,
  assignment_status text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_accountant_links_psychologist_id on public.accountant_links(psychologist_id);
create index idx_accountant_links_accountant_id on public.accountant_links(accountant_id);

create trigger on_accountant_links_updated
  before update on public.accountant_links
  for each row execute procedure public.handle_updated_at();

alter table public.accountant_links enable row level security;

create policy "Users can view own accountant links"
  on public.accountant_links for select
  using (psychologist_id = auth.uid());

create policy "Users can insert accountant links"
  on public.accountant_links for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own accountant links"
  on public.accountant_links for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own accountant links"
  on public.accountant_links for delete
  using (psychologist_id = auth.uid());
