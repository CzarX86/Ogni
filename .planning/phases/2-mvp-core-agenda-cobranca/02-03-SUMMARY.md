---
phase: 2-mvp-core-agenda-cobranca
plan: 02-03
subsystem: backend
type: execute
status: complete
tags: [asaas, payments, pgmq, webhooks, supabase-py]
requires: [02-02]
provides: []
affects: []
tech-stack:
  added: []
  patterns: [supabase-py CRUD, service_role tenant isolation, tenacity retry]
key-files:
  created:
    - backend/app/services/asaas.py
    - backend/app/api/billing.py
    - backend/app/api/asaas_webhooks.py
    - backend/app/services/pgmq_worker.py
  modified:
    - backend/app/main.py
key-decisions:
  - "AsaasClient uses httpx + tenacity: retry on 5xx/timeout/network, exponential backoff 2-10s, 3 attempts"
  - "D-17 manual confirmation: POST /finance/billing/create-charge is separate from attendance status transition"
  - "create_or_find_customer searches by CPF first to prevent duplicate ASAAS customers"
  - "PGMQ worker runs standalone (python -m app.services.pgmq_worker), not inside FastAPI process"
  - "Webhook always returns 200 immediately (ASAAS 30s timeout requirement)"
requirements-completed: [ATT-03, ATT-04]
duration: "inline execution"
completed: "2026-05-22"
---

# Phase 2 Plan 02-03: ASAAS Payment Integration Summary

Backend de integração com gateway de pagamento ASAAS: cliente REST com retry,
endpoint de criação de cobrança com confirmação manual (D-17), webhook receiver
com enfileiramento PGMQ, e worker assíncrono para processamento de eventos.

## Artifacts

| Artifact | Path | Action |
|----------|------|--------|
| ASAAS client | `backend/app/services/asaas.py` | Created |
| Billing API | `backend/app/api/billing.py` | Created |
| ASAAS webhooks | `backend/app/api/asaas_webhooks.py` | Created |
| PGMQ worker | `backend/app/services/pgmq_worker.py` | Created |
| Main router | `backend/app/main.py` | Modified |

## Commits

- `8fe1e8fc` feat(02-03): create ASAAS REST client with httpx + tenacity
- `590e6485` feat(02-03): create billing charge endpoint and ASAAS webhook receiver
- `e406c3be` feat(02-03): create PGMQ worker + wire billing/asaas routers in main.py

## Deviations from Plan

None — plan executed as written. Worktree agents failed due to base ref issue (origin/main instead of gsd/v1.0-milestone); executed inline successfully.

## Self-Check: PASSED
