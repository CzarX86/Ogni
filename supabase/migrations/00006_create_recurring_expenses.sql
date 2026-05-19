-- Migration 00006: Create recurring_expenses table (schema for Phase 2)
-- D-03: UUID PK via gen_random_uuid()
-- D-04: One policy per operation
-- D-05: created_at/updated_at with trigger auto-update

-- ============================================================
-- 1. Create recurring_expenses table
-- ============================================================

create table public.recurring_expenses (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  description text not null,
  value numeric(10,2) not null,
  category text,
  frequency text default 'monthly',
  day_of_month integer,
  active boolean default true,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- ============================================================
-- 2. Index for tenant isolation queries
-- ============================================================

create index idx_recurring_expenses_psychologist_id on public.recurring_expenses(psychologist_id);

-- ============================================================
-- 3. Attach updated_at trigger
-- ============================================================

create trigger on_recurring_expenses_updated
  before update on public.recurring_expenses
  for each row execute procedure public.handle_updated_at();

-- ============================================================
-- 4. RLS: Enable + Policies
-- ============================================================

alter table public.recurring_expenses enable row level security;

create policy "Users can view own recurring expenses"
  on public.recurring_expenses for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own recurring expenses"
  on public.recurring_expenses for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own recurring expenses"
  on public.recurring_expenses for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own recurring expenses"
  on public.recurring_expenses for delete
  using (psychologist_id = auth.uid());
