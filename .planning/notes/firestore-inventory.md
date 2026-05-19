## Firestore Collections Inventory

**Date:** 2026-05-19
**Method:** Analise do `firestore.rules` + `grep -rl` em `backend/app/` e `frontend/src/`
**Status:** Complete

---

### `psychologists`

- **Tipo:** `identify`
- **Referencias no codigo:** 46 arquivos
- **Status:** `migrate_phase1`
- **Tabela PostgreSQL:** `public.psychologists`
- **Decisao:** Tabela central de identidade. FK de todas as tabelas de negocio. Migration na Fase 1 com trigger de auth.

### `patients`

- **Tipo:** `structured`
- **Referencias no codigo:** 30 arquivos
- **Status:** `migrate_phase1`
- **Tabela PostgreSQL:** `public.patients`
- **Decisao:** Dados estruturados com FK para psychologists. Tabela normalizada com RLS multi-tenant.

### `appointments`

- **Tipo:** `structured`
- **Referencias no codigo:** 28 arquivos
- **Status:** `migrate_phase2`
- **Tabela PostgreSQL:** `public.appointments`
- **Decisao:** Schema criado na Fase 1 (plan 01-02). Endpoints de CRUD implementados na Fase 2.

### `invitations`

- **Tipo:** `structured`
- **Referencias no codigo:** 7 arquivos
- **Status:** `migrate_phase2`
- **Tabela PostgreSQL:** `public.invitations`
- **Decisao:** Schema criado na Fase 1. Endpoints na Fase 2.

### `financial_records`

- **Tipo:** `structured`
- **Referencias no codigo:** 7 arquivos
- **Status:** `migrate_phase2`
- **Tabela PostgreSQL:** `public.financial_records`
- **Decisao:** Dados financeiros estruturados. Schema na Fase 1, endpoints e integracao ASAAS na Fase 2.

### `recurring_expenses`

- **Tipo:** `structured`
- **Referencias no codigo:** 3 arquivos
- **Status:** `migrate_phase2`
- **Tabela PostgreSQL:** `public.recurring_expenses`
- **Decisao:** Despesas recorrentes. Schema na Fase 1, endpoints na Fase 2.

### `patient_balances`

- **Tipo:** `structured`
- **Referencias no codigo:** 1 arquivo
- **Status:** `migrate_phase2`
- **Tabela PostgreSQL:** `public.patient_balances`
- **Decisao:** Saldos de pacientes. Schema na Fase 1, endpoints na Fase 2.

### `evolution_notes`

- **Tipo:** `clinical`
- **Referencias no codigo:** 4 arquivos
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.evolution_notes` (JSONB)
- **Decisao:** Dados clinicos. JSONB inicialmente com possibilidade de normalizacao futura (D-02). Fase 4.

### `patient_followups`

- **Tipo:** `clinical`
- **Referencias no codigo:** 1 arquivo
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.patient_followups` (JSONB)
- **Decisao:** Follow-ups de pacientes. JSONB inicialmente. Fase 4.

### `ai_usage_logs`

- **Tipo:** `system`
- **Referencias no codigo:** 8 arquivos
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.ai_usage_logs`
- **Decisao:** Logs de uso de IA. Tabela dedicada com FK para psychologist. Fase 4.

### `ai_status`

- **Tipo:** `config`
- **Referencias no codigo:** 2 arquivos
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.ai_status` (JSONB)
- **Decisao:** Status do sistema de IA. JSONB. Fase 4.

### `tenant_preferences`

- **Tipo:** `config`
- **Referencias no codigo:** 1 arquivo
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.tenant_preferences` (JSONB)
- **Decisao:** Preferencias do tenant. JSONB. Fase 4.

### `tenant_configs`

- **Tipo:** `config`
- **Referencias no codigo:** 1 arquivo
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.tenant_configs` (JSONB)
- **Decisao:** Configuracoes do tenant. JSONB. Fase 4.

### `ai_sessions`

- **Tipo:** `config`
- **Referencias no codigo:** 1 arquivo
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.ai_sessions` (JSONB)
- **Decisao:** Sessoes de IA. JSONB. Fase 4.

### `chat_feedback`

- **Tipo:** `system`
- **Referencias no codigo:** 2 arquivos
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.chat_feedback`
- **Decisao:** Feedback de chat. Tabela dedicada. Fase 4.

### `audit_logs`

- **Tipo:** `system`
- **Referencias no codigo:** 2 arquivos
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.audit_logs`
- **Decisao:** Logs de auditoria. Tabela dedicada. Fase 4.

### `ai_drafts`

- **Tipo:** `system`
- **Referencias no codigo:** 1 arquivo
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.ai_drafts` (JSONB)
- **Decisao:** Rascunhos gerados por IA. JSONB. Fase 4.

### `ai_pre_reports`

- **Tipo:** `system`
- **Referencias no codigo:** 1 arquivo
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.ai_pre_reports` (JSONB)
- **Decisao:** Pre-relatorios de IA. JSONB. Fase 4.

### `ai_followup_batches`

- **Tipo:** `system`
- **Referencias no codigo:** 1 arquivo
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.ai_followup_batches` (JSONB)
- **Decisao:** Lotes de follow-up de IA. JSONB. Fase 4.

### `ai_daily_pre_report_runs`

- **Tipo:** `system`
- **Referencias no codigo:** 1 arquivo
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.ai_daily_pre_report_runs` (JSONB)
- **Decisao:** Execucoes diarias de pre-relatorios. JSONB. Fase 4.

### `clinic_notifications`

- **Tipo:** `system`
- **Referencias no codigo:** 4 arquivos
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.clinic_notifications`
- **Decisao:** Notificacoes da clinica. Tabela dedicada. Fase 4.

### `ai_safety_events`

- **Tipo:** `system`
- **Referencias no codigo:** 1 arquivo
- **Status:** `migrate_phase4`
- **Tabela PostgreSQL:** `public.ai_safety_events`
- **Decisao:** Eventos de seguranca de IA. Tabela dedicada. Fase 4.

---

## Summary

| Classification | Count | Collections |
|---|---|---|
| Migrate Phase 1 | 2 | psychologists, patients |
| Migrate Phase 2 (schema only) | 5 | appointments, invitations, financial_records, recurring_expenses, patient_balances |
| Migrate Phase 4 | 15 | evolution_notes, patient_followups, ai_usage_logs, ai_status, tenant_preferences, tenant_configs, ai_sessions, chat_feedback, audit_logs, ai_drafts, ai_pre_reports, ai_followup_batches, ai_daily_pre_report_runs, clinic_notifications, ai_safety_events |
| Dead Code | 0 | (none -- todas as 22 collections tem pelo menos 1 referencia no codigo) |

**Total collections from firestore.rules:** 22
**Total referenced in code:** 22
**Total dead:** 0

> Nota: O sistema de `auth` (Fase 1) e gerenciado pelo Supabase Auth, nao por uma collection Firestore. As collections `psychologists` e `patients` sao as unicas collections Firestore mapeadas para migracao imediata na Fase 1.
