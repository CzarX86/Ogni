-- Migration 00019: Create agent and feedback tables
-- AI-03: ai_safety_events, ai_alert_queue for crisis detection
-- Feedback: chat_feedback, ai_review_queue for AI feedback curation
-- Agent support: clinical_knowledge for knowledge base, tenant_preferences for agent memory
-- Migrated from Firebase Firestore collections:
--   ai_safety_events, ai_alert_queue, chat_feedback, ai_review_queue,
--   clinical_knowledge_docs / clinical_docs, tenant_preferences

-- ============================================================
-- 1. Create ai_safety_events table (AI-03 crisis detection)
-- ============================================================

create table public.ai_safety_events (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  event_id text not null,
  user_id text,
  message_excerpt text,
  raw_input_hash text,
  keywords text[],
  risk_score int,
  severity text,
  status text default 'escalated',
  created_at timestamptz default now()
);

create index idx_ai_safety_events_psychologist_id on public.ai_safety_events(psychologist_id);
create index idx_ai_safety_events_severity on public.ai_safety_events(severity);
create index idx_ai_safety_events_created_at on public.ai_safety_events(created_at);

alter table public.ai_safety_events enable row level security;

create policy "Users can view own AI safety events"
  on public.ai_safety_events for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own AI safety events"
  on public.ai_safety_events for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own AI safety events"
  on public.ai_safety_events for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own AI safety events"
  on public.ai_safety_events for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 2. Create ai_alert_queue table (AI-03 alert queue)
-- ============================================================

create table public.ai_alert_queue (
  id uuid primary key default gen_random_uuid(),
  event_id text not null,
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  channel text,
  priority text,
  status text default 'pending',
  payload jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_ai_alert_queue_psychologist_id on public.ai_alert_queue(psychologist_id);
create index idx_ai_alert_queue_status on public.ai_alert_queue(status);
create index idx_ai_alert_queue_priority on public.ai_alert_queue(priority);

create trigger on_ai_alert_queue_updated
  before update on public.ai_alert_queue
  for each row execute procedure public.handle_updated_at();

alter table public.ai_alert_queue enable row level security;

create policy "Users can view own AI alert queue"
  on public.ai_alert_queue for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own AI alert queue"
  on public.ai_alert_queue for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own AI alert queue"
  on public.ai_alert_queue for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own AI alert queue"
  on public.ai_alert_queue for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 3. Create chat_feedback table (feedback.py)
-- ============================================================

create table public.chat_feedback (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  feedback_id text not null,
  message_id text not null,
  content text,
  rating text not null,
  tenant_id text,
  path text,
  user_comment text,
  status text default 'pending_curation',
  curated_at timestamptz,
  curated_by text,
  created_at timestamptz default now()
);

create index idx_chat_feedback_psychologist_id on public.chat_feedback(psychologist_id);
create index idx_chat_feedback_rating on public.chat_feedback(rating);
create index idx_chat_feedback_status on public.chat_feedback(status);
create index idx_chat_feedback_created_at on public.chat_feedback(created_at);

alter table public.chat_feedback enable row level security;

create policy "Users can view own chat feedback"
  on public.chat_feedback for select
  using (true);

create policy "Users can insert chat feedback"
  on public.chat_feedback for insert
  with check (true);

create policy "Users can update chat feedback"
  on public.chat_feedback for update
  using (true)
  with check (true);

create policy "Users can delete chat feedback"
  on public.chat_feedback for delete
  using (true);

-- ============================================================
-- 4. Create ai_review_queue table (feedback.py)
-- ============================================================

create table public.ai_review_queue (
  id uuid primary key default gen_random_uuid(),
  review_id text not null,
  feedback_id text,
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  message_id text,
  path text,
  status text default 'open',
  priority int default 2,
  source text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_ai_review_queue_psychologist_id on public.ai_review_queue(psychologist_id);
create index idx_ai_review_queue_status on public.ai_review_queue(status);
create index idx_ai_review_queue_priority on public.ai_review_queue(priority);

create trigger on_ai_review_queue_updated
  before update on public.ai_review_queue
  for each row execute procedure public.handle_updated_at();

alter table public.ai_review_queue enable row level security;

create policy "Users can view own AI review queue"
  on public.ai_review_queue for select
  using (true);

create policy "Users can insert AI review queue"
  on public.ai_review_queue for insert
  with check (true);

create policy "Users can update AI review queue"
  on public.ai_review_queue for update
  using (true)
  with check (true);

create policy "Users can delete AI review queue"
  on public.ai_review_queue for delete
  using (true);

-- ============================================================
-- 5. Create clinical_knowledge table (knowledge.py)
-- ============================================================

create table public.clinical_knowledge (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  title text,
  content text,
  source text,
  tags text[],
  file_name text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_clinical_knowledge_psychologist_id on public.clinical_knowledge(psychologist_id);
create index idx_clinical_knowledge_tags on public.clinical_knowledge using gin(tags);
create index idx_clinical_knowledge_created_at on public.clinical_knowledge(created_at);

create trigger on_clinical_knowledge_updated
  before update on public.clinical_knowledge
  for each row execute procedure public.handle_updated_at();

alter table public.clinical_knowledge enable row level security;

create policy "Users can view own clinical knowledge"
  on public.clinical_knowledge for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own clinical knowledge"
  on public.clinical_knowledge for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own clinical knowledge"
  on public.clinical_knowledge for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own clinical knowledge"
  on public.clinical_knowledge for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 6. Create tenant_preferences table (memory.py)
-- ============================================================

create table public.tenant_preferences (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade unique,
  preferences jsonb default '[]'::jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create index idx_tenant_preferences_psychologist_id on public.tenant_preferences(psychologist_id);

create trigger on_tenant_preferences_updated
  before update on public.tenant_preferences
  for each row execute procedure public.handle_updated_at();

alter table public.tenant_preferences enable row level security;

create policy "Users can view own tenant preferences"
  on public.tenant_preferences for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own tenant preferences"
  on public.tenant_preferences for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own tenant preferences"
  on public.tenant_preferences for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own tenant preferences"
  on public.tenant_preferences for delete
  using (psychologist_id = auth.uid());
