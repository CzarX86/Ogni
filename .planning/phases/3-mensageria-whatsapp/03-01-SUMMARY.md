---
phase: 3-mensageria-whatsapp
plan: 01
subsystem: database + backend
tags:
  - supabase
  - postgresql
  - rls
  - migration
  - whatsapp
  - evolution-api
  - firestore-migration
  - supabase-py

requires:
  - phase: 1-fundacao-supabase-auth-inventario
    provides: Supabase schema patterns, RLS policy template, handle_updated_at function, psychologists table
  - phase: 2-mvp-core-agenda-cobranca
    provides: patients table (acquired whatsapp_notifications_enabled column)

provides:
  - message_templates table (multi-tenant with RLS, 4 policies, 2 indexes)
  - whatsapp_outbox table (idempotency unique index, partial retry index, RLS)
  - chat_messages table (append-only, 3 indexes, RLS, no updated_at)
  - 5 seeded default templates (confirmacao, lembrete_24h, lembrete_1h, boas_vindas, lembrete_pagamento)
  - WhatsAppDispatcher with PostgreSQL storage layer replacing Firestore

affects:
  - plan 03-02 (backend APIs)
  - plan 03-03 (confirmation + reminder)
  - plan 03-04 (frontend services)

tech-stack:
  added: []
  patterns:
    - three-table schema for WhatsApp messaging with RLS and tenant isolation
    - supabase-py storage layer replacing Firestore; flat schema (payload.number -> number, payload.text -> body)
    - idempotency via upsert(on_conflict="idempotency_key") with unique index
    - retry queue query via partial index (status in retrying/pending) + lte(next_retry_at)

key-files:
  created:
    - supabase/migrations/00011_create_whatsapp_tables.sql
  modified:
    - backend/app/services/whatsapp_dispatcher.py

key-decisions:
  - "Upsert with on_conflict='idempotency_key' for dedup — matches Firestore merge=True behavior"
  - "Flat schema for whatsapp_outbox (number, body as top-level columns) instead of nested payload"
  - "_coerce_utc_datetime extended to handle ISO strings from supabase-py responses"
  - "Retry queue query uses partial index idx_outbox_status_retry (status, next_retry_at WHERE status retrying/pending)"
  - "clinic_notifications kept in Firestore — not migrated this phase (fora de escopo)"

patterns-established:
  - "WhatsApp tables follow existing migration pattern: CREATE TABLE -> INDEXES -> TRIGGERS -> RLS + 4 policies per table"
  - "chat_messages is append-only: no updated_at column, no updated_at trigger"
  - "service_role queries always include explicit psychologist_id for tenant isolation"
  - "Firestore collections can co-exist with PostgreSQL for components not yet migrated (rate_limiter, clinic_notifications)"

requirements-completed:
  - WPP-01
  - WPP-02
  - WPP-04

duration: 26min
completed: 2026-05-28
---

# Phase 3 Plan 01: Schema + Dispatcher Migration Summary

**3 PostgreSQL tables (message_templates, whatsapp_outbox, chat_messages) with RLS, seed defaults, and WhatsAppDispatcher storage layer migrated from Firestore to supabase-py**

## Performance

- **Duration:** 26 min
- **Started:** 2026-05-28T09:44:52-03:00
- **Completed:** 2026-05-28T09:48:42-03:00
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments

- Migration 00011 creates 3 tables (`message_templates`, `whatsapp_outbox`, `chat_messages`) with RLS (12 policies total), 2 triggers, 6 indexes
- `whatsapp_notifications_enabled` column added to `patients` for per-patient toggle (D-02)
- 5 default message templates seeded for local-dev-user via `DO $$` block
- `supabase db push` applied successfully to local Supabase environment
- `WhatsAppDispatcher.send_text_reliable()` uses upsert for idempotency with `on_conflict="idempotency_key"`
- `WhatsAppDispatcher.process_retry_queue()` uses PostgreSQL partial index for efficient retry queries
- `WhatsAppDispatcher.process_webhook_event()` no longer writes to `whatsapp_events` Firestore collection — logs via logger instead
- `_mark_dead_letter()` uses supabase-py update by `idempotency_key`
- `_notify_dispatch_deadline()` kept in Firestore `clinic_notifications` (not in migration scope)
- `enforce_rate_limit()` calls preserved (still Firestore-based counters — rate_limiter migration deferred)
- Status mapping: `created->pending`, `retry_scheduled->retrying`, `sent_pending_ack->sent`

## Task Commits

Each task was committed atomically:

1. **Task 1: Create migration 00011** - `5308e901` (feat)
2. **Task 2: Migrate WhatsAppDispatcher** - `e509acd5` (feat)

## Files Created/Modified

- `supabase/migrations/00011_create_whatsapp_tables.sql` (198 lines) — 3 tables, RLS, indexes, triggers, seed defaults
- `backend/app/services/whatsapp_dispatcher.py` (112 lines inserted, 120 lines deleted) — Firestore-to-PostgreSQL storage migration

## Decisions Made

- Used `upsert(on_conflict="idempotency_key")` to emulate Firestore's `merge=True` behavior for idempotency
- Flat schema design for `whatsapp_outbox` — `number` and `body` as top-level columns instead of nested `payload` dict
- `_coerce_utc_datetime` extended to handle ISO strings from `supabase-py` responses (Firestore returned datetime objects natively)
- `process_webhook_event` returns `(0, updated)` instead of `(1, updated)` since raw events are no longer stored in Firestore `whatsapp_events`
- Clinic notifications kept in Firestore — single reference to `self._firestore` for `_notify_dispatch_deadline` only

## Deviations from Plan

None — plan executed exactly as written.

## Issues Encountered

- Docker daemon (Orbstack) was not running initially — needed to start before `supabase db push` would succeed. Expected behavior documented in plan (BLOCKING step).
- Firestore credential dependency in `services/__init__.py` prevents direct module import test without Firebase emulator — verified syntax via AST parse and no-Firestore-message-storage audit instead.
- `supabase sql` CLI command not available in installed version (2.101.0) — verification done via `docker exec` and `supabase db dump` instead.

## User Setup Required

None — all configuration (Supabase local, environment variables) already in place from prior phases.

## Known Stubs

None identified — all tables, RLS, and seed data verified via `supabase db dump` and `docker exec`.

## Threat Flags

None — threat model T-03-01 (tampering), T-03-02 (elevation), T-03-03 (information disclosure), and T-03-SC (supabase-py dependency) all addressed by existing mitigations in implementation.

## Next Phase Readiness

- Schema and storage layer ready for Plan 03-02 (Backend APIs: Webhook, Chat, Templates, Settings)
- `whatsapp_outbox` table ready for enqueue operations from confirmation trigger (Plan 03-03)
- `message_templates` table ready for CRUD endpoints and template editor UI (Plans 03-04, 03-05)
- `chat_messages` table ready for inbound/outbound message storage from chat endpoints

---
*Phase: 3-mensageria-whatsapp*
*Completed: 2026-05-28*
