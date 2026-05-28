---
phase: 3-mensageria-whatsapp
plan: 04
subsystem: frontend
tags:
  - vue
  - typescript
  - composables
  - whatsapp
  - chat
  - templates
  - settings

requires:
  - plan: 03-02
    provides: API endpoints for chat (getMessages, sendMessage, getUnreadCount), templates (CRUD), settings (get/put)

provides:
  - Extended whatsappService with 9 new methods covering chat, templates, and settings
  - useChat composable with reactive messages state, polling, pagination, optimistic inserts
  - useTemplates composable with full CRUD (save, delete, duplicate) and event-type filtering
  - useWhatsAppSettings composable with reactive settings, auto-save via nextTick

affects:
  - plan 03-05 (UI components: PatientChat, MessageTemplateEditor, WhatsAppNotificationToggles)
  - plan 03-06 (integration test)

tech-stack:
  added: []
  patterns:
    - Composable pattern: factory function returning refs + async methods (following useAppointments.ts)
    - optimistic insert on sendMessage for immediate UI feedback
    - setInterval-based polling (15s) with cleanup on onUnmounted
    - Generic updateSetting<K extends keyof NotificationSettings> for type-safe partial updates
    - Auto-save on setting toggle change via nextTick to batch rapid changes

key-files:
  created:
    - frontend/src/composables/useChat.ts (100 lines)
    - frontend/src/composables/useTemplates.ts (95 lines)
    - frontend/src/composables/useWhatsAppSettings.ts (61 lines)
  modified:
    - frontend/src/services/whatsapp.ts (+90 lines, 12 methods total)

key-decisions:
  - "useChat accepts patientId as a parameter (not reactive) — consistent with how PatientChat.vue will receive it as a prop"
  - "Polling interval defaults to 15s per UI-SPEC design contract (Key Design Decision #5)"
  - "sendMessage uses optimistic insert with crypto.randomUUID() fallback for id (in case backend doesn't return one)"
  - "useTemplates.duplicateTemplate appends '(copia)' to the body rather than changing event_type — preserves the original template structure"
  - "useWhatsAppSettings.updateSetting uses generic constraint (K extends keyof NotificationSettings) for type-safe value assignment"
  - "deleteTemplate return type is void — calling api.delete which doesn't accept body per api.ts contract"

duration: ~15min
completed: 2026-05-28
---

# Phase 3 Plan 04: Frontend Service Layer Extension + Composables

**Extended the whatsapp.ts service layer with 9 new methods covering chat, templates, and notification settings, and created 3 Vue composables (useChat, useTemplates, useWhatsAppSettings) following the useAppointments.ts pattern.**

## Performance

- **Duration:** ~15 min
- **Started:** 2026-05-28
- **Completed:** 2026-05-28
- **Tasks:** 2
- **Files created:** 3
- **Files modified:** 1

## Accomplishments

### Task 1: Extended whatsapp.ts with chat, templates, settings endpoints

**New interfaces:**
- `ChatMessage` — full message interface matching backend model (id, psychologist_id, patient_id, direction, body, status, whatsapp_message_id, created_at)
- `Template` — template model with all fields (id, psychologist_id, event_type, body, is_active, provider_template_id, timestamps)
- `NotificationSettings` — settings model with confirmations_enabled, reminders_24h_enabled, reminders_1h_enabled, trigger_moment

**New service methods (9 total, bringing whatsappService to 12):**
- Chat: `getMessages(patientId, params?)`, `sendMessage(patientId, body)`, `getUnreadCount()`
- Templates: `getTemplates(eventType?)`, `createTemplate(data)`, `updateTemplate(id, data)`, `deleteTemplate(id)`
- Settings: `getNotificationSettings()`, `saveNotificationSettings(data)`

All methods call the correct API endpoints via the existing api.get/post/put/delete pattern with proper parameter passing.

### Task 2: Created 3 composables

**useChat.ts** (`frontend/src/composables/useChat.ts`, 100 lines):
- `messages`, `isLoading`, `error`, `unreadCount`, `hasMore` reactive state
- `fetchMessages(params?)` — loads messages with optional pagination support (`before` cursor)
- `sendMessage(body)` — optimistic insert with crypto.randomUUID() fallback; pushes outbound message to local list immediately
- `refreshUnreadCount()` — fetches unread count, silently fails on error
- `startPolling(intervalMs)` / `stopPolling()` — 15s interval for automatic message refresh
- `loadOlder()` — loads 50 older messages on scroll-to-top (pagination)
- Auto-cleanup via `onUnmounted(() => stopPolling())`

**useTemplates.ts** (`frontend/src/composables/useTemplates.ts`, 95 lines):
- `templates`, `isLoading`, `error` reactive state
- `fetchTemplates(eventType?)` — loads templates with optional event_type filter
- `saveTemplate(data)` — create if no id, update if id exists; updates local list on success
- `deleteTemplate(id)` — removes from local list after successful API call
- `duplicateTemplate(id)` — creates new template from existing with "(copia)" appended to body
- `getTemplatesByEventType` — computed that returns a filter function

**useWhatsAppSettings.ts** (`frontend/src/composables/useWhatsAppSettings.ts`, 61 lines):
- `settings` with default values (confirmations and 24h reminders enabled, 1h disabled, trigger_moment='ambos')
- `isLoading`, `error`, `isSaving` reactive state
- `fetchSettings()` — loads current settings from API
- `saveSettings()` — saves current settings; updates local ref with response
- `updateSetting(key, value)` — typed generic for type safety; auto-saves via nextTick to batch rapid changes

### TypeScript Compilation

All 4 files compile without errors against the project's tsconfig.app.json.

## Task Commits

Each task was committed atomically:

1. **Task 1: Extend whatsapp.ts** — `8729d4d1` (feat: extend whatsapp service with chat, templates, settings endpoints)
2. **Task 2: Create 3 composables** — `07a34bf0` (feat: create useChat, useTemplates, useWhatsAppSettings composables)

## Files Created/Modified

- `frontend/src/services/whatsapp.ts` (modified, +90 lines, 12 methods total) — 3 new interfaces + 9 new methods
- `frontend/src/composables/useChat.ts` (new, 100 lines) — chat state composable with polling
- `frontend/src/composables/useTemplates.ts` (new, 95 lines) — template CRUD composable
- `frontend/src/composables/useWhatsAppSettings.ts` (new, 61 lines) — settings composable with auto-save

## Decisions Made

- useChat accepts `patientId` as a string parameter (not a ref), consistent with how PatientChat.vue will receive it as a prop.
- Polling interval defaults to 15s per the UI-SPEC design contract (Key Design Decision #5).
- sendMessage uses optimistic insert with crypto.randomUUID() for the local message id when the backend response doesn't include one.
- duplicateTemplate appends "(copia)" to the body rather than modifying event_type, preserving the original template structure.
- useWhatsAppSettings.updateSetting uses a generic constraint `K extends keyof NotificationSettings` for type-safe value assignment, avoiding `any` type issues.
- deleteTemplate returns void — matching api.delete contract (no body support).

## Deviations from Plan

None — plan executed exactly as written.

## Issues Encountered

- Initial TypeScript compilation found two type issues: (1) messages.value[0] being possibly undefined in loadOlder, (2) `any` not assignable to `never` in updateSetting. Both fixed with null guard and generic constraint respectively.
- npx tsc --strict on single file failed with pre-existing errors in api.ts and supabase.ts (import.meta.env needs module context) — resolved by using project tsconfig.app.json.

## Known Stubs

None identified — all composables wire directly to the api service layer which calls the real backend endpoints implemented in Plan 03-02.

## Threat Flags

None — no new network endpoints, trust boundaries, or security-relevant surface introduced. Message body rendering is handled by Vue's default escaping (v-text pattern recommended by threat model T-03-14). The threat model accepted both XSS risks (T-03-14 and T-03-15) as acceptable given that message bodies are either from WhatsApp (escaped by backend html.escape) or created by the psychologist (self-inflicted).

---

*Phase: 3-mensageria-whatsapp*
*Plan: 04*
*Completed: 2026-05-28*

## Self-Check: PASSED

- [x] `frontend/src/services/whatsapp.ts` — modified (+90 lines, 12 methods, 3 new interfaces)
- [x] `frontend/src/composables/useChat.ts` — created (100 lines, exports useChat with 5 refs + 6 methods)
- [x] `frontend/src/composables/useTemplates.ts` — created (95 lines, exports useTemplates with 5 refs + 5 methods)
- [x] `frontend/src/composables/useWhatsAppSettings.ts` — created (61 lines, exports useWhatsAppSettings with 4 refs + 3 methods)
- [x] Commit `8729d4d1` — Task 1 (service layer extension)
- [x] Commit `07a34bf0` — Task 2 (3 composables)
- [x] All 4 files compile without errors (`npx tsc --noEmit -p tsconfig.app.json`): zero errors
- [x] No post-commit file deletions detected
