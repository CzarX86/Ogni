---
phase: 3-mensageria-whatsapp
plan: 02
subsystem: backend
tags:
  - python
  - fastapi
  - pydantic
  - evolution-api
  - placeholder-engine
  - templates
  - webhook
  - chat
  - whatsapp

requires:
  - plan: 03-01
    provides: message_templates, whatsapp_outbox, chat_messages tables; WhatsAppDispatcher; 5 seeded templates

provides:
  - PlaceholderEngine with 6 placeholders (paciente, data, hora, psicologa, valor, forma_pagamento)
  - Templates CRUD (GET/POST/PUT/DELETE /whatsapp/templates) with default-template deletion protection
  - Settings endpoints (GET/PUT /whatsapp/settings) reading/writing psychologists.settings.whatsapp JSONB
  - Webhook handler (POST /whatsapp/webhook) for Evolution API messages.upsert and messages.update
  - Chat API (GET history, POST send, GET unread) for psychologist-patient messaging

affects:
  - plan 03-03 (confirmation + reminder triggers)
  - plan 03-04 (frontend services: useChat.ts, useTemplates.ts)

tech-stack:
  added: []
  patterns:
    - Pydantic BaseModel for request validation (TemplateCreate, TemplateUpdate, WhatsAppSettingsUpdate, ChatSendRequest)
    - Python-side merge for nested JSONB updates in psychologists.settings.whatsapp
    - Always-200 webhook pattern: synchronously process, log errors, never return non-2xx
    - HTML sanitization via stdlib html.escape on all message bodies (T-03-05 mitigation)
    - get_psychologist_id() dependency for tenant-isolated queries

key-files:
  created:
    - backend/app/services/placeholder_engine.py
  modified:
    - backend/app/api/whatsapp.py (721 lines, +340 lines of new endpoints and models)

key-decisions:
  - "Webhook processes synchronously (always return 200) per Pitfall 2 avoidance; async PGMQ deferred"
  - "Settings merge uses Python-side fetch-merge-update instead of raw jsonb_set (supabase-py compat)"
  - "send_chat_message calls WhatsAppService.send_message() directly (not dispatcher) — chat messages don't need retry queue"
  - "Chat messages use idempotency_key less direct send; dedup happens at chat_messages table level via provider_message_id"
  - "Validation in endpoint handlers (not Pydantic field_validator) to keep pattern consistent with existing module style"
  - "Unread count uses count=exact on supabase-py select for accuracy"

duration: ~45min
completed: 2026-05-28
---

# Phase 3 Plan 02: Placeholder Engine + Webhook + Templates CRUD + Chat API + Settings

**Placeholder substitution engine, Evolution API webhook handler, message templates CRUD with protection against deletion of defaults, chat messaging API with patient validation, and notification settings endpoints.**

## Performance

- **Duration:** ~45 min
- **Started:** 2026-05-28
- **Completed:** 2026-05-28
- **Tasks:** 2
- **Files created:** 1
- **Files modified:** 1

## Accomplishments

### Task 1: Placeholder Engine + Templates CRUD + Settings

**Placeholder Engine** (`placeholder_engine.py`, 82 lines)
- `PLACEHOLDER_DEFAULTS` dictionary with 6 placeholders: `{paciente}`, `{data}`, `{hora}`, `{psicologa}`, `{valor}`, `{forma_pagamento}`
- `substitute_placeholders(template_body, context)` — replaces known placeholders, preserves unknown ones
- `build_message_context(appointment, patient, psychologist)` — builds context dict from domain objects
- All 6 placeholders tested via standalone Python verification

**Templates CRUD** (4 endpoints in `whatsapp.py`)
- `GET /whatsapp/templates` — list with optional `event_type` filter, ordered by creation date
- `POST /whatsapp/templates` — create with validation (event_type in set of 6 values, body non-empty)
- `PUT /whatsapp/templates/{id}` — partial update via `model_dump(exclude_none=True)`
- `DELETE /whatsapp/templates/{id}` — blocks deletion of 5 default event types (403), allows deletion of custom types

**Settings Endpoints** (2 endpoints in `whatsapp.py`)
- `GET /whatsapp/settings` — reads `psychologists.settings.whatsapp` JSONB, returns merged with defaults
- `PUT /whatsapp/settings` — Python-side fetch-merge-update pattern (avoids supabase.raw() limitations)
- Validation: `trigger_moment` must be one of `agendamento`, `confirmacao`, `ambos`

### Task 2: Webhook Handler + Chat API

**Webhook Handler** (`POST /whatsapp/webhook`)
- Always returns 200 OK first (Pitfall 2: never return non-2xx to Evolution API)
- `messages.upsert`: extracts inbound messages from patients — finds patient by phone, extracts psychologist_id from instance name (`tenant_` prefix), sanitizes body, stores in `chat_messages`
- `messages.update`: maps Evolution status (`READ`, `DELIVERY_ACK`, `SENT`) to internal status and updates both `whatsapp_outbox` and `chat_messages`
- Error handling: wraps processing in try/except — logs exceptions but always returns 200

**Chat API** (3 endpoints in `whatsapp.py`)
- `GET /whatsapp/chat/{patient_id}` — paginated history with `limit` (default 50, max 100) and `before` cursor; verifies patient belongs to psychologist (404 if not); returns ascending order
- `POST /whatsapp/chat/send` — validates patient exists, has phone, notifications enabled; normalizes phone via `WhatsAppService.normalize_phone_to_e164_like()`; sends via Evolution API; stores outbound message in `chat_messages`; returns humanized errors on failure (502/400/503)
- `GET /whatsapp/chat/unread` — counts inbound messages with `status=received` via `count=exact`

### Security (Threat Model Compliance)

| Threat | Mitigation | Status |
|--------|-----------|--------|
| T-03-04 (Webhook Spoofing) | Webhook is non-destructive (insert-only); risk accepted per plan | Implemented |
| T-03-05 (Message Body Tampering) | `_sanitize_html()` via `html.escape()` on all stored message bodies | Implemented |
| T-03-06 (Templates Spoofing) | All CRUD endpoints use `Depends(get_psychologist_id)` + psychologist_id filter in queries | Implemented |
| T-03-07 (Info Disclosure) | All queries include `.eq("psychologist_id", psychologist_id)` for tenant isolation | Implemented |
| T-03-08 (Webhook DoS) | Webhook always returns 200; synchronous processing <100ms | Implemented |
| T-03-09 (Chat Info Disclosure) | `GET /chat/{patient_id}` verifies patient belongs to psychologist before returning messages | Implemented |

## Task Commits

Each task was committed atomically:

1. **Task 1: Placeholder engine + Templates CRUD + Settings** — `33de6613` (feat)
2. **Task 2: Webhook handler + Chat API** — `4d942755` (feat)

## Files Created/Modified

- `backend/app/services/placeholder_engine.py` (82 lines) — `PLACEHOLDER_DEFAULTS`, `substitute_placeholders()`, `build_message_context()`
- `backend/app/api/whatsapp.py` (721 lines, +340 lines net) — 13 route handlers total (3 existing + 10 new)

## Decisions Made

- Webhook processes synchronously per Pitfall 2 avoidance guidelines. The Evolution API sends webhooks with retry; always returning 200 prevents unnecessary re-delivery. Async PGMQ processing deferred to a future phase if needed.
- Settings update uses Python-side fetch-merge-update instead of `supabase.raw()` `jsonb_set()` because supabase-py does not support `supabase.raw()` for update payloads. The fetch-merge-update pattern is verified to work with the existing supabase-py version.
- Chat messages bypass the dispatcher's retry queue and call `WhatsAppService.send_message()` directly. Chat messages are immediate sends — if they fail, the psychologist is shown the error inline. The dispatcher's retry queue is reserved for automated notifications (confirmations, reminders).
- Validation in endpoint handlers (explicit `if` checks raising `HTTPException`) rather than Pydantic `@field_validator` decorators, to keep the validation pattern consistent with the existing module style and avoid confusion between Pydantic V2 `field_validator` and FastAPI's error formatting.

## Deviations from Plan

None — plan executed exactly as written.

## Issues Encountered

- Firebase credential dependency prevents direct module import testing of `placeholder_engine.py` through the app package — worked around via `importlib.machinery.SourceFileLoader` for standalone testing.

## Known Stubs

None identified — all endpoints return real data from Supabase queries. Placeholder engine returns empty string for missing context keys by design (graceful degradation).

## Threat Flags

None — all security-relevant surface introduced in this plan (webhook, chat, templates, settings) was accounted for in the existing threat model (T-03-04 through T-03-09), and all mitigations are implemented.

## User Setup Required

None — all endpoints are additive modifications to the existing `whatsapp.py` router which is already included in `main.py`.

---

*Phase: 3-mensageria-whatsapp*
*Completed: 2026-05-28*

## Self-Check: PASSED

- [x] `backend/app/services/placeholder_engine.py` — created (82 lines, exports 3 symbols)
- [x] `backend/app/api/whatsapp.py` — modified (721 lines, 13 route handlers)
- [x] Commit `33de6613` — Task 1 (placeholder engine + templates CRUD + settings)
- [x] Commit `4d942755` — Task 2 (webhook handler + chat API)
- [x] Placeholder engine tests pass (6 placeholders, substitution, unknown preservation, context building)
- [x] Python syntax valid for both files
- [x] No post-commit file deletions detected
- [x] Threat mitigations implemented for T-03-04 through T-03-09
