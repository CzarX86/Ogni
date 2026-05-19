-- Migration 00003: Create patients table + RLS + index
-- D-03: UUID PK via gen_random_uuid()
-- D-04: One policy per operation (SELECT, INSERT, UPDATE, DELETE)
-- D-05: created_at/updated_at with trigger auto-update (no soft-delete in schema)

-- ============================================================
-- 1. Create patients table
-- ============================================================
-- Mapped from Patient model (backend/app/models/schemas.py:212)

create table public.patients (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  name text not null,
  phone text,
  email text,
  birth_date text,
  cpf text,
  address text,
  city text,
  state text,
  occupation text,
  marital_status text,
  emergency_contact_name text,
  emergency_contact_phone text,
  notes text,
  active boolean default true,
  lgpd_consent boolean default false,
  lgpd_consent_at timestamptz,
  lgpd_consent_version text,
  registration_source text,
  invitation_id text,
  avatar_url text,
  avatar_source text,
  avatar_custom_url text,
  avatar_whatsapp_url text,
  avatar_email_url text,
  modality text default 'Particular',
  contract_status text default 'Pendente',
  value_per_session numeric(10,2) default 0.0,
  value_per_month numeric(10,2),
  recurrence text default 'Semanal',
  discharge_date text,
  payment_modality text default 'por_sessao',
  payment_timing text default 'depois',
  session_discount_value numeric(10,2),
  tags jsonb default '[]'::jsonb,
  contract_acceptance jsonb default '[]'::jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- ============================================================
-- 2. Index for tenant isolation queries (Pitfall 4 mitigation)
-- ============================================================

create index idx_patients_psychologist_id on public.patients(psychologist_id);

-- ============================================================
-- 3. Attach updated_at trigger
-- ============================================================

create trigger on_patients_updated
  before update on public.patients
  for each row execute procedure public.handle_updated_at();

-- ============================================================
-- 4. RLS: Enable + Policies (D-04: one policy per operation)
-- ============================================================

alter table public.patients enable row level security;

-- SELECT: user can only view own patients
create policy "Users can view own patients"
  on public.patients for select
  using (psychologist_id = auth.uid());

-- INSERT: user can only insert patients linked to themselves
create policy "Users can insert own patients"
  on public.patients for insert
  with check (psychologist_id = auth.uid());

-- UPDATE: user can only update own patients
-- BOTH USING and WITH CHECK required (Pitfall 2 mitigation)
create policy "Users can update own patients"
  on public.patients for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

-- DELETE: user can only delete own patients
create policy "Users can delete own patients"
  on public.patients for delete
  using (psychologist_id = auth.uid());
