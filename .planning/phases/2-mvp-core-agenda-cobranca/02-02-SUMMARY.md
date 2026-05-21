---
phase: 2-mvp-core-agenda-cobranca
plan: 02-02
subsystem: backend
type: execute
status: complete
tags: [appointments, attendance, billing, supabase-py]
requires: [02-01]
provides: [02-03]
affects: []
tech-stack:
  added: []
  patterns: [supabase-py CRUD, service_role tenant isolation]
key-files:
  created:
    - backend/app/services/billing.py
    - backend/app/api/attendance.py
  modified:
    - backend/app/api/appointments.py
    - backend/app/api/finance.py
    - backend/app/main.py
key-decisions:
  - "ALLOWED_TRANSITIONS dict enforces status workflow: agendado->confirmado|cancelado, confirmado->realizado|cancelado"
  - "Billing triggered on status transition to realizado (ATT-01)"
  - "Package check uses due_date within current month range for active package detection"
requirements-completed: [APT-01, APT-02, APT-03, APT-04, APT-05, ATT-01, ATT-02, ATT-03]
duration: "inline execution"
completed: "2026-05-21"
---

# Phase 2 Plan 02-02: Backend Appointments API + Attendance + Billing Summary

Backend de agendamento reescrito de Firebase para supabase-py com CRUD de consultas,
workflow de status com validação de transições, e engine de cálculo de cobrança
(pacotes mensais + consultas avulsas).

## Artifacts

| Artifact | Path | Action |
|----------|------|--------|
| Billing service | `backend/app/services/billing.py` | Created |
| Appointments API | `backend/app/api/appointments.py` | Rewritten |
| Attendance API | `backend/app/api/attendance.py` | Created |
| Finance records | `backend/app/api/finance.py` | Modified |
| Main router | `backend/app/main.py` | Modified |

## Commits

- `168db71d` feat(02-02): create billing calculation service
- `80ef0e39` feat(02-02): rewrite appointments API + create attendance module
- `9485168e` feat(02-02): wire attendance router into main.py
- `83dcbadb` feat(02-02): migrate GET /finance/records to supabase-py

## Deviations from Plan

None — plan executed exactly as written.

## Self-Check: PASSED
