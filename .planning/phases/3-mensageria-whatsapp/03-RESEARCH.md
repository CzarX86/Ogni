# Phase 3: Mensageria WhatsApp - Research

**Researched:** 2026-05-28
**Domain:** WhatsApp Messaging Integration (Evolution API + Baileys)
**Confidence:** HIGH

## Summary

Esta fase implementa a comunicacao automatica via WhatsApp para o PsicoSecretary: confirmacoes de consulta, lembretes agendados, chat inline psicologa-paciente e templates de mensagem customizaveis. A infraestrutura Evolution API v2.3.7 ja esta rodando via Docker, com um `WhatsAppService` completo e um `WhatsAppDispatcher` funcional que precisa ser migrado de Firestore para PostgreSQL.

O trabalho divide-se em 4 areas principais: (1) migracao do dispatcher do Firestore para PostgreSQL com nova tabela `whatsapp_outbox`, (2) criacao do sistema de templates com 5 templates padrao e 6 placeholders, (3) template de gatilho de confirmacao ao transicionar status do appointment para "confirmado" e scheduler de lembretes via APScheduler, e (4) chat inline psicologa-paciente com webhook da Evolution API para mensagens inbound e UI de chat no frontend.

**Primary recommendation:** Reutilizar `WhatsAppService` como esta, migrar apenas o storage layer do `WhatsAppDispatcher`, criar as 3 novas tabelas PostgreSQL (`whatsapp_outbox`, `message_templates`, `chat_messages`), e construir a UI do chat inline dentro da pagina `PatientDetails.vue` seguindo o padrao de composables existente.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Modelo de Disparo
- **D-01:** Automatico com toggle. Mensagens disparam automaticamente por transicoes de status (confirmacao) e por scheduler (lembretes). Psicologa pode desabilitar via toggle.
- **D-02:** Toggle em dois niveis: global (tela de Configuracoes) + por paciente (paciente so recebe se ambos os niveis estiverem ativos).
- **D-03:** Momento do disparo da confirmacao configuravel por tenant: no agendamento (patient_id definido), na confirmacao (status -> confirmado), ou ambos.
- **D-04:** Stack: Evolution API + Baileys (ja integrado). Arquitetura preparada para migracao futura para WhatsApp Cloud API oficial (Meta).

#### Templates de Mensagem
- **D-05:** 5 templates padrao no MVP: Confirmacao de consulta, Lembrete 24h, Lembrete 1h, Boas-vindas (novo paciente), Lembrete de pagamento. Psicologa pode criar templates adicionais por evento.
- **D-06:** 6 placeholders essenciais: `{paciente}`, `{data}`, `{hora}`, `{psicologa}`, `{valor}`, `{forma_pagamento}`. Substituicao automatica no envio.
- **D-07:** Templates armazenados em tabela `message_templates` no PostgreSQL. Multi-tenant com RLS. Editavel via API.
- **D-08:** Suporte a texto livre (textarea nas Configuracoes) + preparacao estrutural para WhatsApp Business Templates (Meta-approved) no futuro — campo `provider_template_id` na tabela para quando migrar para API oficial.

#### Chat Psicologa-Paciente
- **D-09:** Chat inline no app web (PsicoSecretary). Psicologa digita na interface web, mensagem enviada via Evolution API para o WhatsApp do paciente.
- **D-10:** Historico completo em tabela `chat_messages` no PostgreSQL: mensagens enviadas (outbound) e recebidas (inbound via webhook da Evolution API).
- **D-11:** IA secretaria em 2 fases: **Fase UAT** — IA sugere respostas no chat, psicologa aprova antes do envio. **Fase pos-validacao** — IA autonoma para respostas simples.

#### Dispatcher + Lembretes
- **D-12:** `WhatsAppDispatcher` migrado de Firestore para PostgreSQL. Tabela `whatsapp_outbox` com schema definido.
- **D-13:** Lembretes multiplos e configuraveis por psicologa. Ex: 24h antes e 1h antes da consulta.
- **D-14:** APScheduler existente em `main.py` para verificar lembretes pendentes. Job a cada 15 min.

### Claude's Discretion
- Estrutura exata da UI do chat inline (componentes Vue, layout)
- Formato do editor de templates (textarea simples vs editor rico)
- Estrategia de polling para mensagens inbound (webhook vs polling)
- Indices e otimizacoes do `whatsapp_outbox` para retry queries

### Deferred Ideas (OUT OF SCOPE)
- IA secretaria totalmente autonoma — pos-validacao UAT
- Migracao para WhatsApp Cloud API oficial (Meta) — futuro, quando necessario
- Chat com suporte a midia (audio, imagem, documentos) — fora do escopo do MVP de chat
- Patient self-booking via WhatsApp — Fase 5 (Multi-tenant SaaS)
- Chatbot com arvore de decisao para triagem — Fase 4 (AI Features)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| WPP-01 | Automatic appointment confirmation via WhatsApp (Evolution API) | Trigger em `update_appointment_status_internal` no status -> confirmado. Dispatcher ja existente com retry/logica de idempotencia. Tabela `whatsapp_outbox` para enfileiramento. |
| WPP-02 | Automatic appointment reminders via WhatsApp | APScheduler job `check_whatsapp_reminders` a cada 15 min. Query appointments com start_time dentro da janela de lembrete. Toggles global + paciente. |
| WPP-03 | Psychologist-patient text communication via WhatsApp | Webhook Evolution API `MESSAGES_UPSERT` para inbound. API `POST /chat/send` para outbound. Tabela `chat_messages`. UI inline no PatientDetails. |
| WPP-04 | Approved message templates for notifications | Tabela `message_templates` + 5 defaults seeded via migration. Editor em Settings. Placeholder engine. |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| WhatsApp outbox queue | Database / Storage | Backend | whatsapp_outbox em PostgreSQL, processado pelo dispatcher no backend |
| Message sending (Evolution API) | Backend | — | WhatsAppService faz chamada HTTP para Evolution API. Nao passa pelo frontend. |
| Appointment confirmation trigger | Backend | — | Hook em `update_appointment_status_internal` quando status vira "confirmado" |
| Reminder scheduling | Backend | — | APScheduler job no backend, sem envolvimento do frontend |
| Message template storage | Database / Storage | — | message_templates table com RLS, multi-tenant |
| Template editing UI | Browser / Client | Backend | Settings view no frontend, salva via API |
| Chat psychologist-patient | Browser / Client | Backend / Database | UI no frontend, historico em chat_messages, envio via API |
| Inbound message ingestion | Backend | — | Webhook da Evolution API -> POST /api/whatsapp/webhook -> chat_messages |
| Delivery/read status tracking | Backend | — | Webhook MESSAGES_UPDATE -> atualiza status em whatsapp_outbox |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Evolution API | v2.3.7 | Gateway WhatsApp (Baileys) | Ja integrado via Docker, unico provider definido |
| supabase-py | ^2.x | PostgreSQL queries | Ja usado em todo backend, service_role key |
| APScheduler | ja configurado | Job scheduling | Ja usado em main.py para retry queue e health check |
| httpx | ja instalado | HTTP client async | Ja usado no WhatsAppService para chamadas Evolution API |
| Vue 3 | 3.5 | Frontend framework | Stack definida do projeto |
| shadcn-vue | reka-ui ^2.8 | Componentes UI | Card, Button, Input, Switch, Textarea ja disponiveis |
| lucide-vue-next | ^0.563 | Icones | MessageSquare, CheckCircle2, Send ja disponiveis |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|--------------|
| pgmq | extensao | Async queue | Para processamento de webhooks (opcional, padrao existente com ASAAS) |
| Supabase Realtime | ja configurado | Live updates | Para polling de mensagens inbound no chat (alternativa via webhook para MVP) |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Evolution API + Baileys | WhatsApp Cloud API (Meta) | Meta exige aprovacao de template business e e mais burocratico. Evolution API da mais flexibilidade no MVP. Decisao ja tomada em D-04. |
| Webhook puro | Supabase Realtime | Webhook e o canal primario para inbound (Evolution API envia POST). Realtime pode ser usado como fallback se webhook falhar. |
| PGMQ worker | APScheduler direto | PGMQ seria mais robusto para fila de mensagens (garantia de entrega), mas APScheduler ja esta configurado e funcionando. PGMQ ja usado para ASAAS. |

**Version verification:** Nao e necessario instalar novos pacotes. Toda a stack de mensageria (Evolution API, httpx, supabase-py) ja esta presente no projeto.

## Package Legitimacy Audit

> Nenhum pacote externo novo precisa ser instalado para esta fase. A Evolution API roda via Docker, o backend ja possui httpx/supabase-py, e o frontend ja possui todos os componentes shadcn-vue necessarios. O unico provider e a Evolution API (D-04), ja integrateda e operacional.

| Package | Registry | Age | Downloads | Source Repo | slopcheck | Disposition |
|---------|----------|-----|-----------|-------------|-----------|-------------|
| Nenhum pacote novo | — | — | — | — | — | Nao se aplica |

## Architecture Patterns

### System Architecture Diagram

```mermaid
flowchart TD
    subgraph Frontend
        A[Settings.vue<br/>WhatsApp tab] -->|Connect/Disconnect| API[Backend API]
        B[PatientDetails.vue<br/>Chat Inline] -->|Send message| API
        C[Settings.vue<br/>Template Editor] -->|CRUD templates| API
        D[Settings.vue<br/>Notification Toggles] -->|Save preferences| API
    end

    subgraph Backend
        API --> WA[WhatsApp API Router]
        WA --> WService[WhatsAppService]
        
        subgraph Dispatcher
            OUT[WhatsApp Outbox<br/>whatsapp_outbox table]
            DISP[WhatsAppDispatcher<br/>Storage: PostgreSQL]
            RET[APScheduler Retry Job<br/>1-min interval]
        end
        
        subgraph Reminder
            SCHED[APScheduler<br/>Reminder Job<br/>15-min interval]
            APPT[(appointments table)]
        end
        
        subgraph Webhook
            WH[POST /api/whatsapp/webhook]
            CHAT_MSG[(chat_messages table)]
        end
        
        WService -->|send_message| EVO[Evolution API<br/>v2.3.7 Docker]
        API -->|enqueue| OUT
        DISP -->|dequeue & send| WService
        RET -->|retry failed| DISP
        
        ATT[Attendance API<br/>status -> confirmado] -->|enqueue confirmation| OUT
        SCHED -->|query appointments| APPT
        SCHED -->|enqueue reminder| OUT
        
        EVO -->|MESSAGES_UPSERT webhook| WH
        WH -->|store inbound| CHAT_MSG
        
        API -->|send outbound| WService
        WService -->|store sent| CHAT_MSG
    end

    subgraph Database
        MT[(message_templates)]
        OB[(whatsapp_outbox)]
        CM[(chat_messages)]
        PAT[(patients)]
    end
    
    OUT --> OB
    OUT -->|read templates| MT
    API -->|CRUD| MT
    CHAT_MSG --> CM
    PAT -->|whatsapp_notifications_enabled| DISP
```

### Recommended Project Structure

```
supabase/migrations/
  00011_create_whatsapp_tables.sql     # NOVA: message_templates, whatsapp_outbox, chat_messages

backend/app/
  api/
    whatsapp.py                        # EXISTENTE: adicionar endpoints de chat, webhook, templates
    attendance.py                      # EXISTENTE: adicionar trigger WhatsApp em update_status
  services/
    whatsapp_service.py                # EXISTENTE: reutilizar sem alteracoes
    whatsapp_dispatcher.py             # MODIFICADO: migrar Firestore -> PostgreSQL
    whatsapp_errors.py                 # EXISTENTE: reutilizar
    whatsapp_instance.py               # EXISTENTE: reutilizar
    whatsapp_qr.py                     # EXISTENTE: reutilizar
  main.py                              # EXISTENTE: adicionar job check_whatsapp_reminders

frontend/src/
  composables/
    useChat.ts                         # NOVO: chat state, send message, fetch history, polling
    useTemplates.ts                    # NOVO: template CRUD state
  views/
    Settings.vue                       # EXISTENTE: adicionar template editor, toggles, reminder config
  components/
    patient/
      PatientChat.vue                  # NOVO: chat inline component
    settings/
      MessageTemplateEditor.vue        # NOVO: template form com preview
      WhatsAppNotificationToggles.vue  # NOVO: global + per-patient toggles
```

### Pattern 1: WhatsApp Trigger on Status Transition
**What:** Quando appointment.status muda para "confirmado", enfileirar mensagem de confirmacao no whatsapp_outbox se os toggles permitirem.
**When to use:** Dentro de `update_appointment_status_internal()` em `attendance.py`, apos a transicao de status ser bem-sucedida.
**Example:**
```python
# Inside update_appointment_status_internal() after successful status update
if new_status == "confirmado" and appointment.get("patient_id"):
    await maybe_enqueue_confirmation(supabase, psychologist_id, appointment)

async def maybe_enqueue_confirmation(supabase, psychologist_id: str, appointment: dict):
    # 1. Check global toggle (psychologists.settings.whatsapp.confirmations_enabled)
    settings_result = supabase.table("psychologists").select("settings").eq("id", psychologist_id).execute()
    settings = settings_result.data[0].get("settings", {}) if settings_result.data else {}
    whatsapp_settings = settings.get("whatsapp", {})
    if not whatsapp_settings.get("confirmations_enabled", True):
        return

    # 2. Check patient toggle
    patient = supabase.table("patients").select("phone, whatsapp_notifications_enabled").eq("id", appointment["patient_id"]).execute()
    if not patient.data or not patient.data[0].get("whatsapp_notifications_enabled", True):
        return
    phone = patient.data[0].get("phone")
    if not phone:
        return

    # 3. Get template
    template = get_template(supabase, psychologist_id, "confirmacao")
    body = substitute_placeholders(template["body"], appointment, patient.data[0], psychologist_data)

    # 4. Enqueue
    enqueue_outbox(supabase, psychologist_id, appointment["patient_id"], phone, body, "confirmacao", appointment["id"])
```

### Pattern 2: Placeholder Substitution Engine
**What:** Substituir placeholders como `{paciente}`, `{data}`, `{hora}` por valores reais do appointment/patient.
**When to use:** Antes de enfileirar qualquer mensagem no whatsapp_outbox.
**Example:**
```python
from datetime import datetime

PLACEHOLDER_DEFAULTS = {
    "{paciente}": lambda ctx: ctx["patient_name"],
    "{data}": lambda ctx: datetime.fromisoformat(ctx["start_time"]).strftime("%d/%m/%Y"),
    "{hora}": lambda ctx: datetime.fromisoformat(ctx["start_time"]).strftime("%H:%M"),
    "{psicologa}": lambda ctx: ctx["psychologist_name"],
    "{valor}": lambda ctx: f"R$ {ctx.get('value', 0):.2f}",
    "{forma_pagamento}": lambda ctx: ctx.get("payment_method", ""),
}

def substitute_placeholders(template_body: str, context: dict) -> str:
    result = template_body
    for placeholder, resolver in PLACEHOLDER_DEFAULTS.items():
        if placeholder in result:
            result = result.replace(placeholder, resolver(context))
    return result
```

### Pattern 3: Evolution API Webhook Handler
**What:** Receber webhooks da Evolution API para mensagens inbound e atualizacoes de status de entrega.
**When to use:** Endpoint POST /api/whatsapp/webhook registrado na instancia Evolution API.
**Example:**
```python
@router.post("/webhook")
async def whatsapp_webhook(payload: dict):
    event = payload.get("event", "")
    instance = payload.get("instance", "")
    data = payload.get("data", {})

    if event == "messages.upsert":
        # Extract message details
        key = data.get("key", {})
        message = data.get("message", {})
        remote_jid = key.get("remoteJid", "")
        message_text = (
            message.get("conversation", "")
            or (message.get("extendedTextMessage", {}) or {}).get("text", "")
        )
        from_me = key.get("fromMe", False)
        message_id = key.get("id", "")

        if not from_me and message_text:
            # Inbound message from patient
            # Extract patient_id from remote_jid (phone number)
            phone = remote_jid.split("@")[0]
            patient = supabase.table("patients").select("id").eq("phone", phone).execute()
            if patient.data:
                supabase.table("chat_messages").insert({
                    "psychologist_id": ???,  # Need mapping phone -> psychologist
                    "patient_id": patient.data[0]["id"],
                    "direction": "inbound",
                    "body": message_text,
                    "status": "received",
                    "whatsapp_message_id": message_id,
                    "created_at": "now()",
                }).execute()

    elif event == "messages.update":
        # Update delivery/read status
        process_delivery_update(data)

    return {"ok": True}
```

### Anti-Patterns to Avoid
- **Firestore como storage do dispatcher:** WhatsAppDispatcher atual usa Firestore `whatsapp_messages` collection. Migrar para PostgreSQL seguindo o padrao estabelecido das outras tabelas.
- **Polling como unico metodo para inbound:** Usar webhook da Evolution API como canal primario para mensagens inbound. Polling (ou Realtime) como fallback apenas.
- **Logica de negocio no scheduler:** O scheduler so deve enfileirar lembretes no outbox. A logica de envio com retry ja e responsabilidade do WhatsAppDispatcher.
- **Custom HTTP client no lugar de whatsapp_service:** Nao fazer chamadas HTTP diretas para Evolution API. Sempre usar WhatsAppService que ja tem retry, timeout e error handling.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| HTTP client com retry | Custom retry logic | httpx (ja importado) + metodo `_request()` do WhatsAppService | Ja implementa exponential backoff, retry em 5xx, 4xx sem retry |
| Schedule jobs | Cron externo | APScheduler (ja configurado em main.py) | Ja integrado com async, health check, retry queue |
| Rate limiting | Custom rate limiter | RateLimiter de `rate_limiter.py` (ja usado no dispatcher) | Ja tem enforce_rate_limit com Redis-compatible |
| Validacao de schema Pydantic | Validacao manual | Pydantic BaseModel (ja usado em toda API) | Ja e o padrao do projeto, integrado com FastAPI |
| Auth JWT | Custom token verification | `get_psychologist_id()` de `auth.py` (ja implementado) | Ja extrai psicologa_id do token Supabase/Firebase |

## Common Pitfalls

### Pitfall 1: RLS Silent-Deny em Novas Tabelas
**What goes wrong:** As 3 novas tabelas (`whatsapp_outbox`, `message_templates`, `chat_messages`) precisam de RLS configurada. Sem policies, o Supabase bloqueia tudo silenciosamente.
**Why it happens:** RLS e ativado por default no schema do projeto. Tabelas sem policies explicitas resultam em deny-all.
**How to avoid:** Seguir o padrao das migracoes existentes: enable row level security + 4 policies (select, insert, update, delete) com `psychologist_id = auth.uid()`.
**Warning signs:** 401/403 ao tentar acessar dados de template/mensagens via API.

### Pitfall 2: Webhook da Evolution API sem Retry no Backend
**What goes wrong:** A Evolution API tem retry interno para webhooks (max 10 tentativas, exponential backoff). Mas se o backend estiver down, as mensagens inbound serao perdidas apos as tentativas.
**Why it happens:** O sistema de webhook da Evolution API tem non-retryable status codes (400, 401, 403, 404, 422). Se o backend retornar um desses, a mensagem e descartada.
**How to avoid:** Implementar um endpoint de webhook que SEMPRE retorna 200 OK primeiro, processa de forma assincrona (PGMQ ou task in-memory). Retornar non-2xx apenas se for um erro real de formatacao.
**Warning signs:** Pacientes reportam que mensagens enviadas nao aparecem no chat.

### Pitfall 3: Queue de Lembretes sem Backfill Protection
**What goes wrong:** Ao adicionar o job de lembrete, ele pode tentar enviar lembretes para appointments passados se o job processar appointments sem filtro de data.
**Why it happens:** O scheduler verifica appointments com `start_time` dentro da janela de lembrete. Se a janela for "24h antes", appointments com start_time entre agora+23h e agora+25h serao elegiveis. Sem filtro, appointments passados tambem podem ser selecionados.
**How to avoid:** Sempre adicionar `start_time >= now()` e `start_time <= now() + window_max` na query. Usar idempotency_key para evitar envios duplicados.
**Warning signs:** Pacientes recebem lembretes de consultas que ja aconteceram.

### Pitfall 4: Numero de Telefone sem Normalizacao
**What goes wrong:** O dispatcher ja tem `normalize_phone_to_e164_like()` no WhatsAppService, mas dados de telefone nos pacientes podem estar em formatos variados.
**Why it happens:** Pacientes cadastrados manualmente podem ter numeros com/sem DDD, com/sem 55, com/sem 9 adicional.
**How to avoid:** Sempre normalizar via `WhatsAppService.normalize_phone_to_e164_like()` antes de enfileirar ou enviar mensagens.
**Warning signs:** Evolution API retorna "invalid number" ou "number does not exist".

### Pitfall 5: Instancia WhatsApp Desconectada
**What goes wrong:** A instancia Baileys requer que o celular esteja conectado a internet. Se o celular perder conexao, todas as mensagens falham.
**Why it happens:** Baileys usa QR code scanning para conectar. Se o celular desconectar, a instancia fica em estado "closed" ou "connecting".
**How to avoid:** Monitorar status da instancia no job de lembrete. Se instancia estiver desconectada, marcar mensagens como retry e notificar a psicologa (notificacao in-app). Nao deixar mensagens em pending infinitamente.
**Warning signs:** Acumulo de mensagens "retrying" no whatsapp_outbox, todas falhando com "instance not connected".

## Code Examples

### Schema Migration (00011_create_whatsapp_tables.sql)
```sql
-- Migration 00011: WhatsApp tables for Phase 3
-- message_templates: D-07, whatsapp_outbox: D-12, chat_messages: D-10

-- ============================================================
-- 1. message_templates table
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

create index idx_message_templates_psychologist on public.message_templates(psychologist_id);
create index idx_message_templates_event_type on public.message_templates(psychologist_id, event_type);

create trigger on_message_templates_updated
  before update on public.message_templates
  for each row execute procedure public.handle_updated_at();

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

create unique index idx_outbox_idempotency on public.whatsapp_outbox(idempotency_key);
create index idx_outbox_status_retry on public.whatsapp_outbox(status, next_retry_at)
  where status = 'retrying' OR status = 'pending';
create index idx_outbox_psychologist on public.whatsapp_outbox(psychologist_id);

create trigger on_whatsapp_outbox_updated
  before update on public.whatsapp_outbox
  for each row execute procedure public.handle_updated_at();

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

create index idx_chat_messages_conversation on public.chat_messages(psychologist_id, patient_id, created_at);
create index idx_chat_messages_whatsapp_id on public.chat_messages(whatsapp_message_id);
create index idx_chat_messages_recent on public.chat_messages(psychologist_id, patient_id, created_at desc);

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

-- ============================================================
-- 4. Add whatsapp_notifications_enabled to patients
-- ============================================================
alter table public.patients
  add column if not exists whatsapp_notifications_enabled boolean default true;

-- ============================================================
-- 5. Seed default templates (executed once via separate seed script OR inline)
-- ============================================================
-- Os 5 templates padrao serao inseridos via seed.sql ou via Python no startup,
-- pois precisam ser por tenant (psychologist_id). O seed cria para um tenant
-- especifico ou a criacao acontece no backend quando psicologa acessa Settings.
```

### ChatGPT Composable (useChat.ts)
```typescript
// Source: Project pattern from useAppointments.ts [VERIFIED: codebase]
import { ref } from 'vue'
import { api } from '@/services/api'

export interface ChatMessage {
  id: string
  psychologist_id: string
  patient_id: string
  direction: 'inbound' | 'outbound'
  body: string
  status: string
  whatsapp_message_id: string | null
  created_at: string
}

export function useChat(patientId: string) {
  const messages = ref<ChatMessage[]>([])
  const isLoading = ref(false)
  const error = ref<string | null>(null)
  const unreadCount = ref(0)

  const fetchMessages = async () => {
    isLoading.value = true
    error.value = null
    try {
      const data = await api.get(`/whatsapp/chat/${patientId}`)
      messages.value = data
    } catch (e: any) {
      error.value = e.message || 'Failed to load messages'
    } finally {
      isLoading.value = false
    }
  }

  const sendMessage = async (body: string) => {
    const result = await api.post(`/whatsapp/chat/send`, {
      patient_id: patientId,
      body,
    })
    // Optimistically add to local messages
    messages.value.push({
      id: result.id,
      psychologist_id: result.psychologist_id,
      patient_id: patientId,
      direction: 'outbound',
      body,
      status: 'sent',
      whatsapp_message_id: null,
      created_at: new Date().toISOString(),
    })
    return result
  }

  const refreshUnreadCount = async () => {
    try {
      const data = await api.get(`/whatsapp/chat/unread`)
      unreadCount.value = data.count
    } catch {
      // Silently fail
    }
  }

  return {
    messages,
    isLoading,
    error,
    unreadCount,
    fetchMessages,
    sendMessage,
    refreshUnreadCount,
  }
}
```

### Dispatcher Migration: Storare Layer (Firestore -> PostgreSQL)
```python
# Current (Firestore-based):
class WhatsAppDispatcher:
    def __init__(self):
        self.db = get_firestore_client()  # Firestore

    def _message_ref(self, message_id: str):
        return self.db.collection("whatsapp_messages").document(message_id)

# Target (PostgreSQL-based) - manter mesma interface publica:
class WhatsAppDispatcher:
    def __init__(self):
        self.supabase = get_supabase_client()
        self.max_attempts = int(os.getenv("WHATSAPP_OUTBOX_MAX_ATTEMPTS", "5"))
        self.base_retry_seconds = int(os.getenv("WHATSAPP_OUTBOX_BASE_RETRY_SECONDS", "30"))

    def _upsert_outbox(self, data: dict) -> dict:
        """Insert or update a message in the whatsapp_outbox table."""
        idempotency_key = data.pop("idempotency_key")
        result = self.supabase.table("whatsapp_outbox").upsert({
            "idempotency_key": idempotency_key,
            **data,
            "updated_at": "now()",
        }, on_conflict="idempotency_key").execute()
        return result.data[0] if result.data else {}

    async def send_text_reliable(self, *, instance_name, number, text,
                                  idempotency_key, context_type, context_id=None,
                                  metadata=None) -> dict:
        # 1. Check idempotency
        existing = self.supabase.table("whatsapp_outbox") \
            .select("*") \
            .eq("idempotency_key", idempotency_key) \
            .execute()

        if existing.data:
            status = existing.data[0].get("status")
            if status in ("sent", "delivered", "read"):
                return {"ok": True, "deduplicated": True, ...}
            if status == "dead_letter":
                return {"ok": False, "queued_retry": False, "status": "dead_letter", ...}

        # 2. Rate limiting (reutilizar enforce_rate_limit existente)
        enforce_rate_limit(...)

        # 3. Upsert as pending
        self._upsert_outbox({
            "idempotency_key": idempotency_key,
            "instance_name": instance_name,
            "number": number,
            "body": text,
            "status": "pending",
            "context_type": context_type,
            "context_id": context_id,
            "metadata": metadata or {},
        })

        # 4. Send via WhatsAppService
        send_result = await whatsapp_service.send_message(instance_name, number, text)
        # ... (mesma logica de retry da versao atual, so que usando supabase-py)
```

### Reminder Scheduler Job
```python
async def check_whatsapp_reminders():
    """APScheduler job: verifica appointments com lembretes pendentes a cada 15 min."""
    supabase = get_supabase_client()
    now = datetime.now(timezone.utc)

    # Check reminders for 24h window
    reminders = [
        {"event_type": "lembrete_24h", "hours_before": 24, "tolerance_minutes": 15},
        {"event_type": "lembrete_1h", "hours_before": 1, "tolerance_minutes": 5},
    ]

    for reminder in reminders:
        window_start = now + timedelta(hours=reminder["hours_before"] - 0.5)
        window_end = now + timedelta(hours=reminder["hours_before"] + 0.5)

        # Find appointments within reminder window
        appointments = supabase.table("appointments") \
            .select("*, patient:patients(*)") \
            .gte("start_time", window_start.isoformat()) \
            .lte("start_time", window_end.isoformat()) \
            .in_("status", ["agendado", "confirmado"]) \
            .execute()

        for apt in appointments.data:
            patient = apt.get("patient", {})
            if not patient or not patient.get("phone"):
                continue
            if not patient.get("whatsapp_notifications_enabled", True):
                continue

            # Get psychologist settings (check global toggle)
            psy = supabase.table("psychologists") \
                .select("settings") \
                .eq("id", apt["psychologist_id"]) \
                .execute()
            settings = psy.data[0].get("settings", {}) if psy.data else {}
            whatsapp_settings = settings.get("whatsapp", {})
            if not whatsapp_settings.get("reminders_enabled", True):
                continue

            # Check idempotency (don't send duplicate reminder)
            idempotency_key = f"reminder_{reminder['event_type']}_{apt['id']}"
            existing = supabase.table("whatsapp_outbox") \
                .select("id") \
                .eq("idempotency_key", idempotency_key) \
                .execute()
            if existing.data:
                continue

            # Get template and substitute
            template = get_active_template(supabase, apt["psychologist_id"], reminder["event_type"])
            if not template:
                continue
            body = substitute_placeholders(template["body"], build_context(apt, patient))

            # Enqueue
            enqueue_outbox(supabase, apt["psychologist_id"], patient["id"],
                          patient["phone"], body, reminder["event_type"],
                          apt["id"], idempotency_key)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| WhatsAppDispatcher storage in Firestore | WhatsAppDispatcher storage in PostgreSQL | Esta fase (migracao) | Remove dependencia de Firestore para mensagens. Unifica storage em PostgreSQL. |
| Nenhum webhook de inbound configurado | Webhook Evolution API para mensagens inbound | Esta fase | Habilita chat bidirecional e tracking de status de entrega. |
| Nenhum scheduler de lembrete | APScheduler job para lembretes a cada 15 min | Esta fase | Automatiza lembretes sem intervencao manual. |

**Deprecated/outdated:**
- Colecao Firestore `whatsapp_messages`: sera substituida pela tabela `whatsapp_outbox` no PostgreSQL. Manter compatibilidade durante migracao (dual-write opcional).
- Colecao Firestore `whatsapp_events`: substituida pelo webhook handler que salva em `chat_messages`.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Evolution API webhook envia payload com evento `messages.upsert` no formato `{event, instance, data: {key: {remoteJid, id, fromMe}, message: {conversation}}}` | Architecture Patterns | Payload pode variar entre versoes da Evolution API. Verificar com v2.3.7 especifica. |
| A2 | `get_psychologist_id()` do auth.py funciona tanto para Firebase Auth quanto Supabase Auth | Todo o plano | Se auth migration nao estiver 100%, `psychologist_id` pode ser `None`. Verificar estado da Fase 1. |
| A3 | Supabase Realtime esta funcional no ambiente local | Chat Patterns | Realtime pode precisar de configuracao adicional no `config.toml` ou `publicacao` de tabelas. |
| A4 | A Evolution API aceita webhook em URL HTTP localhost durante desenvolvimento | Webhook | Pode precisar de ngrok/tunnel se Evolution API no Docker nao conseguir resolver localhost do backend. |
| A5 | `psychologists.settings` e um JSONB que aceita aninhamento arbitrario | Schema | Campo `settings` ja existe na tabela `psychologists` como JSONB. Pode nao ter `whatsapp` sub-key ainda. |

## Open Questions (RESOLVED)

1. **Como o webhook da Evolution API chega ao backend em desenvolvimento?**
   - What we know: Evolution API roda em Docker no `localhost:8080`. Backend roda em `localhost:8000`.
   - What's unclear: O container Docker do Evolution API precisa resolver `host.docker.internal:8000` ou o backend precisa estar em uma URL publica.
   - Recommendation: Usar `host.docker.internal:8000` para Evolution API no Docker alcançar o backend local. Em producao, usar URL publica do backend.

2. **Estrategia de polling para mensagens inbound: webhook como unico canal ou polling como fallback?**
   - What we know: Webhook da Evolution API e o canal primario. Tem retry interno com exponential backoff (max 10 tentativas).
   - What's unclear: E confiavel o suficiente para ser o unico canal? E se o servidor estiver em manutencao?
   - Recommendation: Webhook como unico canal para MVP, com log de erros e health check. Se houver perda de mensagens, adicionar polling periodico como fallback.

3. **Qual a estrategia de identificacao de paciente no webhook inbound?**
   - What we know: O webhook envia `remoteJid` que contem o numero de telefone do remetente (ex: `5511999999999@s.whatsapp.net`).
   - What's unclear: Um numero de telefone pode pertencer a multiplos pacientes de psicologas diferentes (em multi-tenant futuro). O `instance` name e a chave para identificar a psicologa.
   - Recommendation: Usar `instance_name` (que e `tenant_{psychologist_id}`) para identificar a psicologa, e `remoteJid` para encontrar o paciente. Ambos sao unicamente identificaveis dentro de um tenant.

4. **IA secretaria no chat: Fase UAT ou postergar completamente?**
   - What we know: D-11 define IA em 2 fases. A Fase UAT envolve IA sugerindo respostas com aprovacao humana.
   - What's unclear: O escopo do MVP de chat inclui apenas o envio manual (psicologa digita) ou ja inclui sugestoes de IA?
   - Recommendation: MVP de chat = apenas envio manual. Sugestoes de IA ficam para fase pos-MVP ou fase UAT separada conforme D-11.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Evolution API (Docker) | Mensageria WhatsApp | Sim (docker-compose.yml) | v2.3.7 | — |
| PostgreSQL (Evolution) | Armazenamento Evolution API | Sim (Docker: evolution_db) | 15-alpine | — |
| Redis (Evolution) | Cache Evolution API | Sim (Docker: evolution_redis) | alpine | — |
| Backend FastAPI | API endpoints | Sim | 0.109+ | — |
| APScheduler | Jobs de lembrete + retry | Sim (ja configurado) | — | — |
| Supabase local | PostgreSQL + Realtime | Depende da Fase 1 | 15 | — |
| supabase-py | Queries PostgreSQL | Sim (ja instalado) | — | — |

**Missing dependencies with no fallback:** Nenhuma. Toda a infraestrutura necessaria ja esta presente (Evolution API Docker, backend com supabase-py, APScheduler).

**Missing dependencies with fallback:**
- Webhook Evolution API em localhost: Se o Docker nao conseguir resolver `host.docker.internal`, usar ngrok ou adicionar entrada no /etc/hosts para rotear Evolution API -> host machine.

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | No | Nao aplicavel (apenas reutiliza auth existente) |
| V3 Session Management | No | Nao aplicavel |
| V4 Access Control | Yes | RLS em todas as novas tabelas + psicologist_id filter |
| V5 Input Validation | Yes | Pydantic models para endpoints + WAF-level sanitizacao de placeholders |
| V6 Cryptography | No | Nao aplicavel (mensagens em texto plano no WhatsApp) |

### Known Threat Patterns for WhatsApp/Evolution API

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Webhook spoofing (falsificar payload Evolution) | Spoofing | Validar `apikey` no header do webhook OU configurar webhook secret na Evolution API |
| Injection via message body | Tampering | Sanitizar `body` antes de armazenar em chat_messages (escapar HTML/JS) |
| RLS bypass via service_role key | Elevation of Privilege | Toda query via supabase-py ja inclui psychologist_id explícito |
| Queue poisoning (injetar mensagens maliciosas no outbox) | Tampering | Validar `body` contra injection antes de enviar para Evolution API |
| Exposicao de dados sensiveis nos templates | Information Disclosure | Placeholders substituem apenas dados do paciente autenticado pelo psicologista |

## Sources

### Primary (HIGH confidence)
- Codigo existente: `whatsapp_service.py`, `whatsapp_dispatcher.py`, `whatsapp.py` (API), `main.py` — tudo verificado no repositorio
- Schema PostgreSQL existente: migrations 00001-00010 — verificado no repositorio
- Frontend patterns: `useAppointments.ts`, `api.ts`, shadcn-vue components — verificado no repositorio
- Evolution API v2.3.7 Docker: `docker/evolution/docker-compose.yml` — verificado no repositorio
- Evolution API Webhook Documentation: `doc.evolution-api.com/v2/en/configuration/webhooks` — verificado via WebFetch

### Secondary (MEDIUM confidence)
- Evolution API webhook payload format: DeepWiki (codigo fonte Evolution API) — estrutura confirmada em documentacao secundaria `[CITED: deepwiki.com/EvolutionAPI/evolution-api/5.2-webhook-integration]`
- Supabase Realtime configuracao: `supabase/config.toml` — confirmado que esta `enabled = true`

### Tertiary (LOW confidence)
- Comportamento exato do webhook da Evolution API v2.3.7 para `messages.upsert` — documentacao descreve estrutura mas payload exato pode variar `[ASSUMED: A1]`

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — toda infra ja existe e foi verificada no repositorio
- Architecture: HIGH — padroes estabelecidos (supabase-py, composables, RLS) se aplicam diretamente
- Pitfalls: MEDIUM-HIGH — documentados da experiencia existente com Evolution API + Baileys

**Research date:** 2026-05-28
**Valid until:** 2026-07-28 (Evolution API v2.x e estavel)
