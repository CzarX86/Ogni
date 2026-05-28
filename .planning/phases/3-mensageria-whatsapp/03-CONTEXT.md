# Phase 3: Mensageria WhatsApp - Context

**Gathered:** 2026-05-28
**Status:** Ready for planning

## Phase Boundary

Disparos automáticos de confirmação e lembrete de consultas via WhatsApp (Evolution API + Baileys), chat inline psicóloga-paciente no app web com histórico bidirecional, templates de mensagem customizáveis por tenant com placeholders, e migração do WhatsAppDispatcher de Firestore para PostgreSQL. Preparado para evolução futura para WhatsApp Cloud API oficial e IA secretária autônoma.

## Implementation Decisions

### Modelo de Disparo

- **D-01:** Automático com toggle. Mensagens disparam automaticamente por transições de status (confirmação) e por scheduler (lembretes). Psicóloga pode desabilitar via toggle.
- **D-02:** Toggle em dois níveis: global (tela de Configurações — habilita/desabilita confirmações e lembretes) + por paciente (paciente só recebe se ambos os níveis estiverem ativos).
- **D-03:** Momento do disparo da confirmação configurável por tenant: no agendamento (patient_id definido), na confirmação (status → confirmado), ou ambos.
- **D-04:** Stack: Evolution API + Baileys (já integrado). Arquitetura preparada para migração futura para WhatsApp Cloud API oficial (Meta).

### Templates de Mensagem

- **D-05:** 5 templates padrão no MVP: Confirmação de consulta, Lembrete 24h, Lembrete 1h, Boas-vindas (novo paciente), Lembrete de pagamento. Psicóloga pode criar templates adicionais por evento.
- **D-06:** 6 placeholders essenciais: `{paciente}`, `{data}`, `{hora}`, `{psicologa}`, `{valor}`, `{forma_pagamento}`. Substituição automática no envio.
- **D-07:** Templates armazenados em tabela `message_templates` no PostgreSQL (schema: `id`, `psychologist_id`, `event_type`, `body`, `is_active`, `created_at`, `updated_at`). Multi-tenant com RLS. Editável via API.
- **D-08:** Suporte a texto livre (textarea nas Configurações) + preparação estrutural para WhatsApp Business Templates (Meta-approved) no futuro — campo `provider_template_id` na tabela para quando migrar para API oficial.

### Chat Psicóloga-Paciente

- **D-09:** Chat inline no app web (PsicoSecretary). Psicóloga digita na interface web, mensagem enviada via Evolution API para o WhatsApp do paciente.
- **D-10:** Histórico completo em tabela `chat_messages` no PostgreSQL: mensagens enviadas (outbound) e recebidas (inbound via webhook da Evolution API). Schema: `id`, `psychologist_id`, `patient_id`, `direction` (inbound/outbound), `body`, `status`, `whatsapp_message_id`, `created_at`.
- **D-11:** IA secretária em 2 fases: **Fase UAT** — IA sugere respostas no chat, psicóloga aprova antes do envio. **Fase pós-validação** — IA autônoma para respostas simples (confirmações, remarcações), psicóloga assume quando necessário.

### Dispatcher + Lembretes

- **D-12:** `WhatsAppDispatcher` migrado de Firestore para PostgreSQL. Tabela `whatsapp_outbox` com schema: `id`, `psychologist_id`, `patient_id`, `instance_name`, `number`, `body`, `status` (pending/retrying/sent/failed/dead_letter), `attempts`, `max_attempts`, `next_retry_at`, `last_error`, `idempotency_key`, `created_at`, `updated_at`.
- **D-13:** Lembretes múltiplos e configuráveis por psicóloga. Ex: 24h antes e 1h antes da consulta. Cada lembrete com template, timing e toggle independentes. Configuração armazenada em `message_templates` (um registro por evento/timing).
- **D-14:** APScheduler existente em `main.py` para verificar lembretes pendentes. Job a cada 15 min: consulta appointments com `start_time` dentro da janela de lembrete, verifica toggles (global + paciente), enfileira no `whatsapp_outbox`. Retry queue já existe no dispatcher.

### Claude's Discretion

- Estrutura exata da UI do chat inline (componentes Vue, layout)
- Formato do editor de templates (textarea simples vs editor rico)
- Estratégia de polling para mensagens inbound (webhook vs polling)
- Índices e otimizações do `whatsapp_outbox` para retry queries

## Canonical References

### Project-level
- `.planning/PROJECT.md` — Core Value, Constraints, Key Decisions, Stack atual
- `.planning/REQUIREMENTS.md` — WPP-01 a WPP-04, traceability
- `.planning/ROADMAP.md` — Fase 3: Mensageria WhatsApp
- `.planning/STATE.md` — Estado atual (Fase 2 completa, 40%)

### Phase 1-2 context (carry-over decisions)
- `.planning/phases/1-fundacao-supabase-auth-inventario/1-CONTEXT.md` — D-01 a D-09 (auth, schema, RLS, multi-tenant)
- `.planning/phases/2-mvp-core-agenda-cobranca/2-CONTEXT.md` — D-10 a D-17 (appointments, status workflow, billing, ASAAS)

### Existing WhatsApp infrastructure
- `backend/app/services/whatsapp_service.py` — Evolution API client (send_message, instance management, QR code)
- `backend/app/services/whatsapp_dispatcher.py` — Outbox/dispatcher com retry queue (a ser migrado para PostgreSQL)
- `backend/app/services/whatsapp_errors.py` — Error handling e humanização de erros
- `backend/app/services/whatsapp_instance.py` — Instance management helpers
- `backend/app/services/whatsapp_qr.py` — QR code utilities
- `backend/app/api/whatsapp.py` — REST endpoints para instance management (6 endpoints)
- `backend/app/agents/tools/whatsapp.py` — WhatsApp tool para AI agents
- `docker/evolution/docker-compose.yml` — Evolution API v2.3.7 + PostgreSQL + Redis

### Frontend patterns
- `frontend/src/composables/useAppointments.ts` — Padrão de composable a ser seguido (useChat, useWhatsApp)
- `frontend/src/components/ui/` — shadcn-vue components (Card, Input, Button, Badge, etc.)

### Integration
- `.planning/codebase/INTEGRATIONS.md` — Evolution API: endpoint, auth, dependencies, outbox/dispatcher docs

## Existing Code Insights

### Reusable Assets
- **WhatsAppService** (`whatsapp_service.py`): Cliente Evolution API completo — `send_message()`, `get_instance_status()`, `create_instance()`, `get_qr_code()`, `logout_instance()`. Reutilizar diretamente, sem reescrita.
- **WhatsAppDispatcher** (`whatsapp_dispatcher.py`): Lógica de outbox, retry, dead letter, idempotency key, webhook processing — migrar storage layer de Firestore para PostgreSQL, mantendo lógica de negócio.
- **APScheduler** (`main.py`): Já configurado com jobs para health check e WhatsApp retry queue. Adicionar job de lembrete.
- **Auth service** (`auth.py`): `get_psychologist_id()` como FastAPI Depends — reutilizar.
- **Supabase client** (`supabase.py`): `get_supabase_client()` — reutilizar.

### Established Patterns
- Backend: Router → supabase-py query → Pydantic model (manter)
- Frontend: Composable pattern com Vue 3 Composition API (manter)
- Multi-tenant: `psychologist_id` em toda query e tabela, RLS (manter)
- Scheduler: APScheduler com jobs registrados condicionalmente via env vars (manter)

### Integration Points
- **Appointment status transitions** (`attendance.py`): Ponto de trigger para confirmação WhatsApp. Quando status → `confirmado`, enfileirar mensagem no outbox se toggles permitirem.
- **Main.py scheduler**: Adicionar `check_whatsapp_reminders` job ao scheduler existente.
- **Evolution API webhook**: Configurar endpoint para receber mensagens inbound e inserir em `chat_messages`.
- **Patient settings**: Adicionar campo `whatsapp_notifications_enabled` na tabela `patients` ou em tabela de preferências.

## Specific Ideas

- **Fase UAT → Autônoma para IA:** Começar com IA sugerindo respostas (psicóloga clica "Enviar"). Mover gradualmente para IA autônoma conforme validação de eficiência. Métricas: taxa de aceitação de sugestões, tempo de resposta, satisfação.
- **Preparação WhatsApp Cloud API:** Estruturar `WhatsAppService` com interface que permita trocar o provider (Evolution → Cloud API) sem reescrever consumers. Campo `provider` nos templates para quando migrar.
- **Editor de templates:** Textarea com preview em tempo real dos placeholders substituídos. Exemplo: "Olá {paciente}, sua consulta está confirmada para {data} às {hora}." → preview com dados mock.

## Deferred Ideas

- IA secretária totalmente autônoma — pós-validação UAT
- Migração para WhatsApp Cloud API oficial (Meta) — futuro, quando necessário
- Chat com suporte a mídia (áudio, imagem, documentos) — fora do escopo do MVP de chat
- Patient self-booking via WhatsApp — Fase 5 (Multi-tenant SaaS)
- Chatbot com árvore de decisão para triagem — Fase 4 (AI Features)

---

*Phase: 3-Mensageria-WhatsApp*
*Context gathered: 2026-05-28*
