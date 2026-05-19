# Phase 2: MVP Core — Agenda, Presença e Cobrança - Context

**Gathered:** 2026-05-19
**Status:** Ready for planning

## Phase Boundary

Psicóloga consegue gerenciar agenda (visualizar, criar slots, agendar, cancelar), registrar presença de pacientes em consultas, calcular valores a cobrar (pacotes mensais + consultas avulsas), e integrar com gateway de pagamento ASAAS (boleto, cartão, Pix).

## Implementation Decisions

### Agenda Model

- **D-10:** Appointments são modelados como tabela normalizada com FK para psychologist e patient. Cada appointment tem status workflow: agendado → confirmado → realizado → cancelado.
- **D-11:** Slots de agenda são appointments com patient_id=NULL (vagas disponíveis). Agendamento = setar patient_id no slot.

### Presença e Cobrança

- **D-12:** Registro de presença via appointment status transition (confirmado → realizado) dispara cálculo de cobrança. Pacotes mensais vs consultas avulsas determinados por financial_records.
- **D-13:** Pacotes mensais: valor fixo por mês, N consultas incluídas. Consultas avulsas: cobradas individualmente acima do pacote ou quando não há pacote ativo.

### ASAAS Integration

- **D-14:** Integração ASAAS via API REST. Backend cria cobranças (Pix/boleto/cartão), recebe webhooks de confirmação de pagamento. Webhooks processados via PGMQ para idempotência.
- **D-15:** Pagamentos conciliados automaticamente via webhook ASAAS → financial_records.status atualizado. Retry com exponential backoff em caso de falha.

### Frontend

- **D-16:** Calendário usa biblioteca de date-picker/calendar compatível com Vue 3 (manter padrão do projeto). Visualização mensal/semanal/diária.
- **D-17:** Fluxo de cobrança integrado ao appointment: ao marcar presença, sistema calcula e exibe valor a cobrar. Confirmação manual da psicóloga antes de gerar cobrança ASAAS.

### Claude's Discretion

- Escolha de biblioteca de calendário para Vue 3
- Estrutura exata dos endpoints de financial_records
- Estratégia de cache para disponibilidade de slots

## Canonical References

### Project-level
- `.planning/PROJECT.md` — Core Value, Constraints, Key Decisions
- `.planning/REQUIREMENTS.md` — APT-01 a APT-05, ATT-01 a ATT-04
- `.planning/ROADMAP.md` — Fase 2 completa
- `.planning/STATE.md` — Estado atual do projeto

### Phase 1 artifacts (carry-over decisions)
- `.planning/phases/1-fundacao-supabase-auth-inventario/1-CONTEXT.md` — D-01 a D-09 (auth, schema, RLS)
- `.planning/phases/1-fundacao-supabase-auth-inventario/1-RESEARCH.md` — Patterns e pitfalls

### Existing Schema (from Phase 1, Plan 02)
- `supabase/migrations/00004_create_appointments.sql` — appointments table (schema-only)
- `supabase/migrations/00005_create_financial_records.sql` — financial_records table (schema-only)
- `supabase/migrations/00006_create_recurring_expenses.sql` — recurring_expenses table (schema-only)
- `supabase/migrations/00007_create_patient_balances.sql` — patient_balances table (schema-only)

## Existing Code Insights

### Reusable Assets
- **Patients CRUD** (`backend/app/api/patients.py`): Padrão supabase-py CRUD já estabelecido na Fase 1. Replicar para appointments e financial_records.
- **Auth service** (`backend/app/services/auth.py`): `get_psychologist_id()` como FastAPI Depends — reutilizar em todos os novos endpoints.
- **Supabase client** (`backend/app/services/supabase.py`): Singleton `get_supabase_client()` — reutilizar.
- **Frontend composables** (`useAuth`): Padrão Composition API — reutilizar para `useAppointments`, `useFinance`.

### Established Patterns
- Backend: Router → supabase-py query → Pydantic model (manter)
- Frontend: Composable pattern com Vue 3 Composition API (manter)
- Auth: FastAPI Depends injection via `get_psychologist_id()`
- Multi-tenant: `psychologist_id` em toda query

### Integration Points
- **ASAAS API:** Nova integração. Webhook receiver + PGMQ queue.
- **Evolution API:** Existente em `docker/evolution/docker-compose.yml`. Reutilizar para WhatsApp notifications.
- **Frontend calendar:** Novo componente de calendário para Vue 3.

## Deferred Ideas

- AI-powered appointment scheduling (Fase 4)
- Patient self-booking portal (Fase 5)
- Automated recurring billing (Fase 5)

---
*Phase: 2-MVP-Core-Agenda-Cobranca*
*Context gathered: 2026-05-19*
