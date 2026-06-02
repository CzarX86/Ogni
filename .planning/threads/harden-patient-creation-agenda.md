---
slug: harden-patient-creation-agenda
title: Hardening Patient Creation → Agenda + Atomic RPC
status: in_progress
created: 2026-06-02
updated: 2026-06-02
---

# Thread: Hardening Patient Creation → Agenda + Atomic RPC

## Goal

Garantir que o fluxo de criação de paciente com `default_appointment` seja atômico, com detecção de conflitos de agenda, inicialização de billing, e reatividade no frontend.

## Context

Auditoria do fluxo `POST /patients` → `_sync_patient_default_schedule` → agenda revelou:

1. **Sem atomicidade**: patient insert + schedule sync são duas chamadas separadas. Se sync falha, patient fica sem consultas.
2. **Conflito silencioso**: EXCLUDE constraint `no_double_booking` (migration 00010) previne double-booking no DB, mas erro chega como 500 genérico.
3. **Billing não inicializado**: `patient_balances` só era criado na primeira cobrança (UPSERT). Inconsistente.
4. **Frontend não reativo**: Criar paciente com horário padrão não atualizava a agenda.

### Decisões (do CONTEXT.md)

| Área | Decisão |
|------|---------|
| Conflito | Rejeitar com 409 + detalhes dos conflitos |
| Atomicidade | RPC Postgres `create_patient_with_schedule` |
| WhatsApp boas-vindas | Deferido |
| Billing init | `patient_balances` com balance=0 na criação |
| Frontend | Refetch automático da agenda |
| API response | Manter só `patient_id` |

## Changes Made

### 1. Migration 00035 — RPC Atômica
**File:** `supabase/migrations/00035_create_patient_with_schedule_rpc.sql`

RPC `create_patient_with_schedule(p_patient JSONB, p_psychologist_id UUID)`:
- Insere patient em `public.patients`
- Gera 4 semanas de appointments se `default_appointment` setado
- Pre-check de conflitos: detecta overlaps antes de inserir, retorna `SCHEDULE_CONFLICT` com JSON dos conflitos
- Insere `patient_balances` com balance=0
- Tudo em uma transação PostgreSQL
- `SECURITY DEFINER` + verificação `auth.uid() = p_psychologist_id`

### 2. Backend — create_patient refatorado
**File:** `backend/app/api/patients.py`

- `create_patient` chama `.rpc("create_patient_with_schedule", ...)` em vez de insert + sync separados
- CPF validation mantida em Python (antes da RPC)
- `SCHEDULE_CONFLICT` tratado como HTTP 409 com corpo `{message, conflicts}`
- Adicionado `import logging` e `import json`

### 3. Billing — UPSERT → UPDATE
**Files:** `backend/app/services/billing.py`, `backend/app/services/pgmq_worker.py`

- `billing.py:134-156`: UPDATE com fallback insert (legacy patients sem balance)
- `pgmq_worker.py:84-99`: mesmo tratamento

### 4. Frontend — Reatividade da Agenda
**Files:**
- `frontend/src/composables/useAppointments.ts` — exporta `appointmentsVersion` ref + `triggerAppointmentsRefresh()`
- `frontend/src/views/Patients.vue` — chama `triggerAppointmentsRefresh()` após criar paciente com `default_appointment`
- `frontend/src/components/agenda/AgendaCalendar.vue` — watch `appointmentsVersion` → refetch no range atual
- `frontend/src/components/agenda/AgendaCalendarPremium.vue` — idem

## References

- `.planning/hardening/patient-creation-agenda-CONTEXT.md` — decisões completas
- `.planning/intel/database-triggers.md` — trigger system
- `.planning/intel/failure-patterns.md` — padrões de falha conhecidos
- `supabase/migrations/00010_alter_appointments_add_timerange.sql` — EXCLUDE constraint `no_double_booking`
- `supabase/migrations/00004_create_appointments.sql` — base appointments
- `supabase/migrations/00007_create_patient_balances.sql` — patient_balances schema

## Deferred

- WhatsApp welcome message (template "boas_vindas") na criação do paciente
- APScheduler sync imediato para consultas recém-criadas
- Idempotência na criação de paciente (nome+phone hash)

## Next Steps

- Aplicar migration 00035: `supabase db push --local` ✓ (já aplicado)
- Rodar backend e testar fluxo: criar paciente com `default_appointment`
- Verificar `patient_balances` inicializado
- Testar conflito de horário → 409 com detalhes
- Testar frontend: agenda atualiza automaticamente após criação
- Verificar `update_patient` — ainda usa `_sync_patient_default_schedule` Python (não RPC). Avaliar se migrar para RPC também.
