# Roadmap — PsicoSecretary

## Fase 1: Fundação Supabase + Auth + Inventário
**Objetivo:** Setup do Supabase local, inventário de collections Firestore, modelagem PostgreSQL,
autenticação e dados base (psychologists + patients).
**Entregas:**
- Supabase CLI + Docker rodando localmente
- Inventário completo das collections Firestore com triagem de dead code
- Modelagem PostgreSQL de todas as collections (inclusive as que serão migradas depois)
- Schema com `psychologist_id` em todas as tabelas e RLS configurada
- Supabase Auth substituindo Firebase Auth (email/password)
- Endpoints de auth migrados (login, registro, reset de senha)
- Tabelas `psychologists` e `patients` criadas
- Mock auth para desenvolvimento local
**Status:** Complete
**Dependências:** Nenhuma
**Nota:** O inventário está incluso nesta fase como pré-requisito interno. Não é fase separada.
**Plans:** 5 plans

Plans:
- [x] 01-01-PLAN.md — Infraestrutura Supabase local + Inventário Firestore + Migration inicial
- [x] 01-02-PLAN.md — Schema PostgreSQL + RLS (todas tabelas de negócio) + Schema Push [BLOCKING]
- [x] 01-03-PLAN.md — Backend: Migração Auth (Firebase -> Supabase) + SupabaseClient singleton
- [x] 01-04-PLAN.md — Frontend: Substituição Firebase Auth -> Supabase Auth
- [x] 01-05-PLAN.md — Patient CRUD: Migração Firebase -> PostgreSQL via supabase-py

## Fase 2: MVP Core — Agenda, Presença e Cobrança
**Objetivo:** Psicóloga consegue gerenciar agenda, registrar presença e cobrar.
**Entregas:**
- Gerenciamento de agenda (visualização, slots, agendamento, cancelamento)
- Registro de presença em consultas
- Cálculo de valor a cobrar (pacotes mensais + consultas avulsas)
- Integração com gateway de pagamento ASAAS (boleto, cartão, Pix)
**Status:** Complete
**Dependências:** Fase 1
**Plans:** 5 plans

Plans:
- [x] 02-01-PLAN.md — Schema Evolution (migration 00010: start_time/end_time, EXCLUDE constraint, financial_records additions) + Dependency Installation (tenacity, @fullcalendar/*) [BLOCKING]
- [x] 02-02-PLAN.md — Backend: Appointments API (CRUD, status workflow, scheduling) + Attendance (status transition -> billing trigger) + Billing Calculation Engine [BLOCKING]
- [x] 02-03-PLAN.md — Backend: ASAAS Integration (AsaasClient, charge creation, webhook receiver, PGMQ worker)
- [x] 02-04-PLAN.md — Frontend: Agenda Calendar (FullCalendar, AppointmentForm, Agenda view, BR locale)
- [x] 02-05-PLAN.md — Frontend: Billing Flow (BillingSummary confirmation modal, PaymentHistory, ASAAS charge confirmation)

## Fase 3: Mensageria WhatsApp
**Objetivo:** Disparos automáticos de confirmação, lembretes e comunicação via WhatsApp (Evolution API).
**Entregas:**
- Confirmação automática de consulta via WhatsApp
- Lembretes de consulta
- Comunicação psicóloga-paciente
- Templates de mensagem aprovados
**Status:** Complete
**Dependências:** Fase 2
**Plans:** 5 plans

Plans:
- [x] 03-01-PLAN.md — Schema (message_templates, whatsapp_outbox, chat_messages) + RLS + seed defaults + WhatsAppDispatcher storage migration (Firestore -> PostgreSQL) [BLOCKING]
- [x] 03-02-PLAN.md — Backend: Placeholder engine + Webhook handler + Chat/Templates/Settings API endpoints
- [x] 03-03-PLAN.md — Backend: Confirmation trigger (attendance.py status->confirmado) + Reminder scheduler (APScheduler, 15min)
- [x] 03-04-PLAN.md — Frontend: Service layer (whatsapp.ts) + Composables (useChat, useTemplates, useWhatsAppSettings)
- [x] 03-05-PLAN.md — Frontend: PatientChat.vue + MessageTemplateEditor.vue + WhatsAppNotificationToggles.vue + integracao nas views

## Fase 4: Migração de Funcionalidades Existentes
**Objetivo:** Migrar o restante das funcionalidades clínicas e financeiras diretamente para o PostgreSQL (Supabase), completando a transição definitiva.
**Entregas:**
- Notas de evolução
- Supervisão clínica
- Financeiro completo (registros, despesas recorrentes, saldos)
- AI agents e assistente (conforme necessidade)
**Status:** In Progress
**Dependências:** Fase 1
**Plans:** 9 plans

Plans:
- [x] 04-01-PLAN.md — Schema Foundation: migrations + embedding service (pgvector, clinical_notes, supervision, admin tables)
- [x] 04-02-PLAN.md — Invitations: invitations.py data layer swap + PatientInvitation.vue adaptation
- [x] 04-03-PLAN.md — Finance Core: finance.py + billing_catalog + mock_payments migration + Finance.vue
- [x] 04-04-PLAN.md — Clinical Notes + pgvector: pre_consultation_pipeline + clinical_ai + Records.vue semantic search (AI-01, AI-02)
- [x] 04-05-PLAN.md — Supervision: supervision.py data layer swap + SupervisionHub.vue (SUP-01, SUP-02)
- [x] 04-06-PLAN.md — Admin Refactoring: admin.py sub-routers + migrate all admin/ sub-routers (CLI-01, CLI-02, CLI-03)
- [x] 04-07-PLAN.md — Services Migration: prompt_registry + approval_manager + usage_tracker + feature_access + orb_branding + agent_manager + model_router
- [x] 04-08-PLAN.md — AI Agents + Frontend: 7 tool files + ai.py + chat.py + whatsapp.py + feedback.py (AI-03, AI-04)
- [ ] 04-09-PLAN.md — Cleanup: FirebaseService removal + secondary API files + Firebase Admin SDK removal

## Fase 5: Multi-tenant SaaS
**Objetivo:** Permitir múltiplas psicólogas/consultórios com isolamento de dados e faturamento.
**Entregas:**
- Onboarding multi-tenant
- Convites
- Faturamento por tenant
- Métricas e admin por tenant
**Status:** Future
**Dependências:** Fase 4
**Nota:** Schema já inclui `psychologist_id` desde a Fase 1. O trabalho aqui é
interface de onboarding, gestão de múltiplos tenants e faturamento da plataforma.
