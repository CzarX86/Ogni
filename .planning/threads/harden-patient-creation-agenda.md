---
slug: harden-patient-creation-agenda
title: Hardening Patient Creation → Agenda + Atomic RPC
status: resolved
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

### 1. Migration 00035 — RPC Atômica (create)
**File:** `supabase/migrations/00035_create_patient_with_schedule_rpc.sql`

RPC `create_patient_with_schedule(p_patient JSONB, p_psychologist_id UUID)`:
- Insere patient em `public.patients`
- Gera 4 semanas de appointments se `default_appointment` setado
- Pre-check de conflitos: detecta overlaps antes de inserir, retorna `SCHEDULE_CONFLICT` com JSON dos conflitos
- Insere `patient_balances` com balance=0
- Tudo em uma transação PostgreSQL
- `SECURITY DEFINER` + verificação `auth.uid() = p_psychologist_id`

### 2. Migration 00036 — RPC Atômica (update)
**File:** `supabase/migrations/00036_sync_patient_schedule_rpc.sql`

RPC `sync_patient_schedule(p_patient_id, p_old_default_appointment, p_new_default_appointment, p_discharge_date, p_psychologist_id)`:
- Pre-computa novos slots antes de qualquer deleção (fail-fast)
- Pre-check de conflitos excluindo o próprio paciente
- Deleta appointments do schedule antigo (day_of_week + time match)
- Deleta appointments após discharge_date
- Insere novos appointments
- Tudo em uma transação PostgreSQL

### 3. Backend — create_patient + update_patient refatorados
**File:** `backend/app/api/patients.py`

- `create_patient`: chama `.rpc("create_patient_with_schedule", ...)` em vez de insert + sync separados
- `update_patient`: chama `.rpc("sync_patient_schedule", ...)` em vez de `_sync_patient_default_schedule` Python
- `_sync_patient_default_schedule` removida (~100 linhas de Python substituídas por RPC)
- CPF validation mantida em Python (antes da RPC)
- `SCHEDULE_CONFLICT` tratado como HTTP 409 com corpo `{message, conflicts}` para ambos
- Parsing robusto da exceção supabase-py (APIError com dict-like message)
- `result.data` tratado como lista (comportamento real do supabase-py para RPC)
- Imports `timedelta` e `uuid` removidos (não mais necessários)

### 4. Billing — UPSERT → UPDATE
**Files:** `backend/app/services/billing.py`, `backend/app/services/pgmq_worker.py`

- `billing.py:134-156`: UPDATE com fallback insert (legacy patients sem balance)
- `pgmq_worker.py:84-99`: mesmo tratamento

### 5. Frontend — Reatividade da Agenda
**Files:**
- `frontend/src/composables/useAppointments.ts` — exporta `appointmentsVersion` ref + `triggerAppointmentsRefresh()`
- `frontend/src/views/Patients.vue` — chama `triggerAppointmentsRefresh()` após criar paciente com `default_appointment`
- `frontend/src/components/agenda/AgendaCalendar.vue` — watch `appointmentsVersion` → refetch no range atual
- `frontend/src/components/agenda/AgendaCalendarPremium.vue` — idem

## Test Results (2026-06-02)

Todos os cenários testados e passando:

| Cenário | Resultado |
|---------|-----------|
| Criar paciente com default_appointment | 200, 4 appointments criados |
| Criar paciente sem default_appointment | 200, 0 appointments |
| Criar paciente com conflito de horário | 409, array de conflitos com detalhes |
| Atualizar schedule do paciente | 200, schedule sincronizado |
| patient_balances inicializado | balance=0 confirmado |
| Frontend reactivity | watch appointmentsVersion → refetch |

### Bug corrigido durante teste
- **supabase-py RPC result**: `result.data` retorna lista, não dict. Código original fazia `result.data["patient_id"]` → TypeError → 500. Corrigido com `isinstance(result.data, list)` check.
- **Mock psychologist FK**: Mock UID `2aeb61ac-da77-4496-bc8f-bfdba092623b` não existia na tabela `psychologists`. Inserido manualmente.
- **SCHEDULE_CONFLICT parsing**: supabase-py embrulha exceção Postgres em `APIError` com dict. Parsing original com `split(":")` quebrado. Corrigido com busca de JSON array aninhado.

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

- N/A (thread resolved)
