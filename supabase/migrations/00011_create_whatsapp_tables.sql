-- Migration 00011: WhatsApp tables for Phase 3 (Mensageria WhatsApp)
-- message_templates: D-07, whatsapp_outbox: D-12, chat_messages: D-10
--
-- Objectives:
--   1. Create message_templates table (multi-tenant with RLS)
--   2. Create whatsapp_outbox table (dispatch queue with retry)
--   3. Create chat_messages table (append-only message log)
--   4. Add whatsapp_notifications_enabled to patients
--   5. Seed 5 default templates for local-dev-user

-- ============================================================
-- 1. message_templates table
-- D-07: Templates armazenados em PostgreSQL, multi-tenant com RLS
-- D-08: Campo provider_template_id para preparacao Meta API
-- ============================================================
create table public.message_templates (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  event_type text not null,  -- confirmacao, lembrete_24h, lembrete_1h, boas_vindas, lembrete_pagamento, custom
  body text not null,
  is_active boolean default true,
  provider_template_id text,  -- D-08: preparacao para API oficial Meta
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- Index for tenant isolation queries
create index idx_message_templates_psychologist on public.message_templates(psychologist_id);

-- Index for template lookups by event type within a tenant
create index idx_message_templates_event_type on public.message_templates(psychologist_id, event_type);

-- Trigger auto-update updated_at on row modification
create trigger on_message_templates_updated
  before update on public.message_templates
  for each row execute procedure public.handle_updated_at();

-- RLS: Enable + Policies (Pitfall 1 mitigation)
alter table public.message_templates enable row level security;

create policy "Users can view own templates"
  on public.message_templates for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own templates"
  on public.message_templates for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own templates"
  on public.message_templates for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own templates"
  on public.message_templates for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 2. whatsapp_outbox table
-- D-12: Dispatcher queue com retry, idempotency, dead letter
-- ============================================================
create table public.whatsapp_outbox (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  patient_id uuid references public.patients(id) on delete set null,
  instance_name text not null,
  number text not null,
  body text not null,
  status text default 'pending',  -- pending, retrying, sent, failed, dead_letter
  attempts integer default 0,
  max_attempts integer default 5,
  next_retry_at timestamptz,
  last_error text,
  idempotency_key text not null,
  context_type text default 'generic',  -- confirmacao, lembrete, chat, agent_tool
  context_id text,
  provider_message_id text,
  metadata jsonb default '{}'::jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- Unique index for idempotency key (empresas deduplicacao)
create unique index idx_outbox_idempotency on public.whatsapp_outbox(idempotency_key);

-- Partial index for retry queue queries (status in retrying/pending and next_retry_at not null)
create index idx_outbox_status_retry on public.whatsapp_outbox(status, next_retry_at)
  where status = 'retrying' or status = 'pending';

-- Index for tenant isolation queries
create index idx_outbox_psychologist on public.whatsapp_outbox(psychologist_id);

-- Trigger auto-update updated_at on row modification
create trigger on_whatsapp_outbox_updated
  before update on public.whatsapp_outbox
  for each row execute procedure public.handle_updated_at();

-- RLS: Enable + Policies (Pitfall 1 mitigation)
alter table public.whatsapp_outbox enable row level security;

create policy "Users can view own outbox"
  on public.whatsapp_outbox for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own outbox"
  on public.whatsapp_outbox for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own outbox"
  on public.whatsapp_outbox for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own outbox"
  on public.whatsapp_outbox for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 3. chat_messages table
-- D-10: Historico completo de mensagens inbound/outbound
-- Append-only: sem updated_at column, sem trigger updated_at
-- ============================================================
create table public.chat_messages (
  id uuid primary key default gen_random_uuid(),
  psychologist_id uuid not null references public.psychologists(id) on delete cascade,
  patient_id uuid not null references public.patients(id) on delete cascade,
  direction text not null,  -- inbound, outbound
  body text not null,
  status text default 'sent',  -- sent, delivered, read, received, failed
  whatsapp_message_id text,
  created_at timestamptz default now()
);

-- Index for conversation history queries (psychologist + patient + time)
create index idx_chat_messages_conversation on public.chat_messages(psychologist_id, patient_id, created_at);

-- Index for webhook lookup by provider message id
create index idx_chat_messages_whatsapp_id on public.chat_messages(whatsapp_message_id);

-- Index for recent messages display (psychologist + patient, descending time)
create index idx_chat_messages_recent on public.chat_messages(psychologist_id, patient_id, created_at desc);

-- RLS: Enable + Policies (Pitfall 1 mitigation)
alter table public.chat_messages enable row level security;

create policy "Users can view own chat messages"
  on public.chat_messages for select
  using (psychologist_id = auth.uid());

create policy "Users can insert own chat messages"
  on public.chat_messages for insert
  with check (psychologist_id = auth.uid());

create policy "Users can update own chat messages"
  on public.chat_messages for update
  using (psychologist_id = auth.uid())
  with check (psychologist_id = auth.uid());

create policy "Users can delete own chat messages"
  on public.chat_messages for delete
  using (psychologist_id = auth.uid());

-- ============================================================
-- 4. Add whatsapp_notifications_enabled to patients
-- D-02: Toggle em dois niveis (global + paciente)
-- ============================================================
alter table public.patients
  add column if not exists whatsapp_notifications_enabled boolean default true;

-- ============================================================
-- 5. Seed default templates
-- D-05: 5 templates padrao para o psicologo local-dev-user
-- Usa DO $$ block para verificar se o psicologo existe
-- ============================================================
do $$
declare
  v_psychologist_id uuid;
begin
  -- Get the first psychologist as a default seed target.
  -- WARNING: LIMIT 1 targets an arbitrary psychologist (insertion-order dependent).
  -- This is safe for local-dev seeding where only one psychologist exists.
  -- In production, a real psychologist could receive inappropriate default templates.
  select id into v_psychologist_id from public.psychologists limit 1;

  if v_psychologist_id is not null then
    -- Insert 5 default templates, skipping duplicates
    insert into public.message_templates (psychologist_id, event_type, body) values
      (v_psychologist_id, 'confirmacao',
       'Ola {paciente}, sua consulta com a {psicologa} esta confirmada para {data} as {hora}. Qualquer duvida, estamos a disposicao.'),
      (v_psychologist_id, 'lembrete_24h',
       'Lembrete: Voce tem consulta com a {psicologa} amanha, {data} as {hora}. Confirmamos sua presenca?'),
      (v_psychologist_id, 'lembrete_1h',
       'Lembrete: Sua consulta com a {psicologa} e em 1 hora, {data} as {hora}.'),
      (v_psychologist_id, 'boas_vindas',
       'Ola {paciente}! Seja bem-vindo(a) ao consultorio da {psicologa}. Em breve entraremos em contato para agendar sua primeira consulta.'),
      (v_psychologist_id, 'lembrete_pagamento',
       'Ola {paciente}! Lembramos que o pagamento da consulta de {data} no valor de {valor} pode ser feito via {forma_pagamento}.')
    on conflict do nothing;
  end if;
end;
$$;
