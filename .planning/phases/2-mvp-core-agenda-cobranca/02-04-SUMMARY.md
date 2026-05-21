---
phase: 2-mvp-core-agenda-cobranca
plan: 04
subsystem: ui
tags: [fullcalendar, vue3, calendar, appointments, brazilian-locale]

# Dependency graph
requires:
  - phase: 02-01 (schema evolution)
    provides: schedules/appointments table schema and backend API
  - phase: 02-02 (backend appointments API)
    provides: GET/POST/PATCH /appointments endpoints
provides:
  - FullCalendar v6 Vue 3 wrapper with monthly/weekly/daily views
  - useAppointments composable for fetching and mutating appointments
  - AppointmentForm modal with create-slot and schedule-patient modes
  - /agenda psychologist calendar page route
affects:
  - 02-05 (finance/billing plan) - attendance marking triggers billing
  - Future real-time slot availability

# Tech tracking
tech-stack:
  added: []
  patterns:
    - FullCalendar v6 Vue 3 component with BR locale
    - Reactive composable for appointment CRUD operations
    - Context menu with conditional status transitions

key-files:
  created:
    - frontend/src/composables/useAppointments.ts
    - frontend/src/components/agenda/AgendaCalendar.vue
    - frontend/src/components/agenda/AppointmentForm.vue
    - frontend/src/views/Agenda.vue
  modified:
    - frontend/src/router/index.ts

key-decisions:
  - "FullCalendar options (locale, 24h, slot duration, business hours) stored in component, not composable - follows plan guidance"
  - "Patients list fetched directly in AgendaCalendar via api.get, not via a usePatients composable (does not exist in codebase)"
  - "Context menu positioned using fixed positioning with overlay click-to-close pattern"

patterns-established:
  - "Calendar events mapped from Appointment model with explicit color coding (gray=slot, blue=scheduled, red=cancelled)"
  - "Status context menu shows only valid transitions per current appointment status"
  - "All mutations refresh calendar via getApi().refetchEvents()"

requirements-completed:
  - APT-01
  - APT-02
  - APT-03
  - APT-04
  - APT-05
  - ATT-01

# Metrics
duration: 1min
completed: 2026-05-20
---

# Phase 2 Plan 04: Agenda Calendar Summary

**FullCalendar v6 Vue 3 calendar with BR locale, 24h time format, monthly/weekly/daily views, and appointment management context menu**

## Performance

- **Duration:** 1 min
- **Started:** 2026-05-20T19:29:11Z
- **Completed:** 2026-05-20T19:30:05Z
- **Tasks:** 3/3
- **Files modified:** 5 (4 created, 1 modified)

## Accomplishments

- Created useAppointments composable with fetchAppointments (date range), createSlot, schedulePatient, and updateStatus methods following the ref-based reactive pattern from useAuth.ts
- Built AgendaCalendar.vue as a FullCalendar v6 wrapper with BR Portuguese locale (pt-BR), 24h time format, monthly/weekly/daily view switching, clinical hours (07:00-21:00), 30-min slots, and Seg-Sex business hours
- Calendar event color coding: gray for open slots, blue for scheduled appointments, red for cancelled
- Context menu on event click shows status transition options filtered by current status: agendado can confirm or cancel, confirmado can mark presence or cancel, terminal states (realizado, cancelado) show informational text
- AppointmentForm modal with three modes: create-slot (datetime + duration picker), schedule-patient (patient dropdown select), and view-existing (read-only details)
- Agenda.vue page view wrapping the calendar
- /agenda route added to router with /calendario alias, requiresAuth meta, lazy import

## Task Commits

Each task was committed atomically:

1. **Task 1: Create useAppointments composable** - `ff41087f` (feat)
2. **Task 2: Create AgendaCalendar.vue with FullCalendar** - `cf33b89d` (feat)
3. **Task 3: Create AppointmentForm, Agenda view, and router** - `44002a63` (feat)

## Files Created/Modified

- `frontend/src/composables/useAppointments.ts` - Appointment CRUD composable (fetchAppointments, createSlot, schedulePatient, updateStatus) with Appointment interface
- `frontend/src/components/agenda/AgendaCalendar.vue` - FullCalendar v6 Vue 3 wrapper with BR locale, 24h time, color-coded events, and status context menu
- `frontend/src/components/agenda/AppointmentForm.vue` - Modal dialog with three interaction modes: create slot, schedule patient, view details
- `frontend/src/views/Agenda.vue` - Full agenda page view wrapping the calendar component
- `frontend/src/router/index.ts` - Added /agenda route (alias: /calendario) with lazy import

## Decisions Made

- FullCalendar options (initialView, slotMinTime, businessHours, locale) stored entirely in the component's `calendarOptions` computed, keeping the composable free of calendar UI state
- Patients list fetched directly via `api.get('/patients/')` in the calendar component since no usePatients composable exists in the codebase yet
- Context menu uses fixed positioning with a full-screen transparent overlay to handle clicking outside to dismiss
- Router uses lazy import for Agenda view consistent with all other route patterns in the codebase

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - all FullCalendar packages are already in package.json dependencies.

## Next Phase Readiness

- Full calendar interface ready for the psychologist to view and manage appointments
- Status transitions (agendado > confirmado > realizado) wired to the backend API
- Ready for Plan 02-05 finance/billing which consumes realized appointments for billing calculation

---
*Phase: 2-mvp-core-agenda-cobranca*
*Plan: 04 (Agenda Calendar Frontend)*
*Completed: 2026-05-20*

## Self-Check: PASSED

- `frontend/src/composables/useAppointments.ts` - FOUND
- `frontend/src/components/agenda/AgendaCalendar.vue` - FOUND
- `frontend/src/components/agenda/AppointmentForm.vue` - FOUND
- `frontend/src/views/Agenda.vue` - FOUND
- `.planning/phases/2-mvp-core-agenda-cobranca/02-04-SUMMARY.md` - FOUND
- Commits: ff41087f, cf33b89d, 44002a63, b013ec64 - All FOUND
