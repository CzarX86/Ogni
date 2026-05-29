-- Migration 00012: Create clinical_notes table + pgvector extension
-- D-03: JSONB body + vector(1536) embedding column for semantic search
-- D-03a: pgvector enabled from day 1 for AI agent RAG and supervision pattern matching
-- Enables: match_clinical_notes RPC function for cosine similarity search
--
-- Requirements: SUP-02 (patient follow-ups), AI-01 (pre-consultation report),
--   AI-02 (post-consultation summary), AI-03 (crisis detection)

-- ============================================================
-- 1. Enable pgvector extension
-- ============================================================

CREATE EXTENSION IF NOT EXISTS vector;

-- ============================================================
-- 2. Create clinical_notes table
-- ============================================================

create table public.clinical_notes (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  patient_id uuid not null references public.patients(id) on delete cascade,
  type text not null,
  body jsonb not null,
  embedding vector(1536),
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- ============================================================
-- 3. Indexes for tenant isolation and common queries
-- ============================================================

create index idx_clinical_notes_psychologist_id on public.clinical_notes(psychologist_id);
create index idx_clinical_notes_patient_id on public.clinical_notes(patient_id);
create index idx_clinical_notes_created_at on public.clinical_notes(created_at);
create index idx_clinical_notes_type on public.clinical_notes(type);

-- ============================================================
-- 4. Attach updated_at trigger
-- ============================================================

create trigger on_clinical_notes_updated
  before update on public.clinical_notes
  for each row execute procedure public.handle_updated_at();

-- ============================================================
-- 5. RLS: Enable + Policies
-- ============================================================

alter table public.clinical_notes enable row level security;

create policy "Users can view own clinical notes"
  on public.clinical_notes for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own clinical notes"
  on public.clinical_notes for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own clinical notes"
  on public.clinical_notes for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own clinical notes"
  on public.clinical_notes for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 6. Create match_clinical_notes RPC function for semantic search
-- ============================================================

create or replace function match_clinical_notes(
  query_embedding vector(1536),
  match_threshold float,
  match_count int,
  p_psychologist_id uuid
)
returns table(
  id uuid,
  patient_id uuid,
  body jsonb,
  similarity float
)
language sql stable
as $$
  select
    id,
    patient_id,
    body,
    1 - (embedding <=> query_embedding) as similarity
  from clinical_notes
  where psychologist_id = p_psychologist_id
    and embedding is not null
    and 1 - (embedding <=> query_embedding) > match_threshold
  order by embedding <=> query_embedding
  limit match_count;
$$;
