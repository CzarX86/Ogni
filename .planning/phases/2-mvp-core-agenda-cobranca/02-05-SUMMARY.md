---
phase: 2-mvp-core-agenda-cobranca
plan: 02-05
subsystem: frontend
type: execute
status: complete
tags: [billing, payments, asaas, agenda, vue]
requires: [02-04]
provides: []
affects: []
tech-stack:
  added: []
  patterns: [Vue 3 composables, shadcn-vue UI, FullCalendar integration]
key-files:
  created:
    - frontend/src/composables/useFinance.ts
    - frontend/src/components/finance/BillingSummary.vue
    - frontend/src/components/finance/PaymentHistory.vue
    - frontend/src/views/PatientPayments.vue
  modified:
    - frontend/src/components/agenda/AgendaCalendar.vue
    - frontend/src/router/index.ts
key-decisions:
  - "BillingSummary modal appears after status->realizado, showing calculated amount from backend"
  - "D-17: chargeAmount=0 shows 'Incluso no pacote' with Ok button; chargeAmount>0 shows billing type selector + Gerar Cobranca"
  - "PaymentHistory receives records as props (no self-fetching) for flexibility"
  - "PIX copy-to-clipboard via navigator.clipboard.writeText"
requirements-completed: [ATT-02, ATT-03, ATT-04]
duration: "inline execution"
completed: "2026-05-27"
---

# Phase 2 Plan 02-05: Frontend Billing Flow Summary

Frontend de fluxo de cobrança: modal de confirmação (D-17) integrado ao calendário,
histórico de pagamentos com badges de status, e rota dedicada para extrato do paciente.

## Artifacts

| Artifact | Path | Action |
|----------|------|--------|
| useFinance composable | `frontend/src/composables/useFinance.ts` | Created |
| BillingSummary modal | `frontend/src/components/finance/BillingSummary.vue` | Created |
| PaymentHistory table | `frontend/src/components/finance/PaymentHistory.vue` | Created |
| PatientPayments view | `frontend/src/views/PatientPayments.vue` | Created |
| AgendaCalendar | `frontend/src/components/agenda/AgendaCalendar.vue` | Modified |
| Router | `frontend/src/router/index.ts` | Modified |
| Billing service | `backend/app/services/billing.py` | Modified (financial_record_id fix) |

## Commits

- `7032cf00` feat(02-05): create useFinance composable for billing and payments
- `48f90b83` feat(02-05): create BillingSummary and PaymentHistory components
- `98dd1d7c` fix(02-02): return financial_record_id in billing calculation response
- `1d93f654` feat(02-05): wire BillingSummary modal into AgendaCalendar + add /financeiro/paciente route

## Deviations from Plan

- `financial_record_id` added to billing.py response (needed for frontend ASAAS charge creation — was missing from original implementation)
- Worktree agent failed due to base ref issue (origin/main instead of gsd/v1.0-milestone); executed inline successfully

## Self-Check: PASSED
