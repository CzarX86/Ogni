# Core Feature Readiness Report

Date: 2026-06-01
Scope: Full-stack analysis (backend FastAPI + frontend Vue 3)
Audit basis: Code read at commit HEAD; DORMANT state documented in `system-module-inventory.md` (2026-05-30)

---

## 1. Patient Management

**Status: WORKING**

### Backend (`/backend/app/api/patients.py`)
- `POST /patients` -- Create patient (with avatar resolution)
- `GET /patients` -- List patients (search, filter by active/inactive, pagination, sort)
- `GET /patients/{id}` -- Get single patient
- `PUT /patients/{id}` -- Update patient (with avatar resolution)
- `DELETE /patients/{id}` -- Soft-delete (sets `active=false`)
- `POST /patients/{id}/reactivate` -- Reactivate archived patient
- `POST /patients/{id}/avatar/refresh` -- Reprocess avatar sources
- `POST /patients/{id}/ai/process-evolution` -- AI-assisted evolution drafting
- Follow-up trackers CRUD (`/patients/{id}/trackers`)
- AI-generated follow-up suggestions (`/patients/{id}/ai/generate-trackers`)

### Frontend (`/frontend/src/views/Patients.vue`, `PatientDetails.vue`)
- Route `/patients` (alias `/pacientes`) -- active
- Route `/patients/:id` -- active
- Navbar links: "Pacientes" under "Clinica" group (psychologist perspective)
- Available to both `owner` and `psychologist` perspectives

### What works
- Full CRUD for patients (create, read, update, soft-delete)
- Search by name/phone/email/CPF
- Pagination (up to 200 records)
- Avatar resolution from multiple sources
- Follow-up trackers with AI-generated suggestions

### What's broken/missing
- No hard-delete (only soft-delete via active=false -- intentional design)
- `patient_follow_ups` table is referenced but may not be in standard migration chain (noted in code)

---

## 2. Agenda / Appointments

**Status: PARTIAL**

### Backend (`/backend/app/api/appointments.py`)
- `GET /appointments` -- List appointments by date range
- `POST /appointments` -- Create appointment (with overlap detection)
- `PATCH /appointments/{id}/schedule` -- Assign patient to a slot
- `PATCH /appointments/{id}/status` -- Update status (imports `update_appointment_status_internal` from `attendance.py`)

### Backend (`/backend/app/api/attendance.py` -- router DORMANT but file still importable)
- The `update_appointment_status_internal` function handles status transitions ("agendado" -> "confirmado" -> "realizado" / "cancelado")
- WhatsApp confirmation triggers on status change to "confirmado"
- Auto-billing charge calculation on "realizado" status

### Frontend (`/frontend/src/views/Agenda.vue`, components: `AgendaCalendar.vue`, `AppointmentForm.vue`, `AvailabilityManager.vue`, `TimelineWidget.vue`)
- Route `/agenda` (alias `/calendario`) -- active
- Navbar links: "Agenda" under "Clinica" group (psychologist perspective)
- Available to both `owner` and `psychologist` perspectives

### What works
- Create appointments with date/time, title, color
- List appointments by date range window
- Assign patients to appointment slots
- Status transitions (including auto-billing and WhatsApp confirmation on status change)
- Overlap detection at DB level (exclusion constraint)

### What's broken/missing
- **Attendance router is disabled.** The `attendance.py` file exists and its `update_appointment_status_internal` function is locally imported by `appointments.py`, so status transitions work. But any dedicated attendance-only endpoints (if they existed) are not mounted.
- No appointment editing endpoint (no PUT/PATCH for appointment itself -- only status and schedule)
- No appointment deletion endpoint
- No recurring appointment creation
- No appointment categories/types beyond free-form title

### Critical Blockers
- No dedicated appointment editing route
- No appointment deletion route

---

## 3. Finance / Billing

**Status: WORKING (Comprehensive)**

### Backend
**`/backend/app/api/finance.py`** (top-level router prefix `/finance`):
- `GET /finance/dashboard` -- Monthly realized + forecast + trend (6 months)
- `GET /finance/records` -- List financial records (by patient, paginated)
- `POST /finance/records` -- Create record (auto-marks appointment as paid)
- `PUT /finance/records/{id}` -- Update record
- `DELETE /finance/records/{id}` -- Delete record
- `GET /finance/recurring-expenses` -- List (auto-seeds defaults on first call)
- `POST /finance/recurring-expenses` -- Create (with amount history tracking)
- `PUT /finance/recurring-expenses/{id}` -- Update (with value_valid_from history)
- `DELETE /finance/recurring-expenses/{id}` -- Delete
- `GET /finance/patient-balance/{id}` -- Get patient balance
- `POST /finance/patient-balance` -- Update/create patient balance
- `GET /finance/export-accountant` -- Monthly accountant export
- `GET /finance/patient-statement/{id}` -- Detailed session + payment history
- `GET /finance/accountant/dashboard` -- Accountant per-psychologist report
- `GET /finance/accountant/portfolio` -- Accountant multi-psychologist portfolio
- `GET /finance/accountant/settlement` -- Accountant settlement totals
- `GET /finance/accountant/export` -- Full accountant report export
- `POST /finance/accountant/routines/close-month` -- Month closure
- Mock payment endpoints for testing

**`/backend/app/api/billing.py`** (prefix `/finance/billing`):
- `POST /finance/billing/create-charge` -- Create ASAAS charge (PIX/boleto)

**`/backend/app/api/finance/records.py`** and **`/finance/recurring.py`** -- Sub-routers with additional record/recurring operations.

### Frontend
- `Finance.vue` -- Active route `/finance` (alias `/financeiro`)
- Components: `BillingSummary.vue`, `OwnerFinanceDashboard.vue`, `PatientFinanceDashboard.vue`, `PaymentHistory.vue`
- Navbar links: "Financeiro" under "Financeiro" group (psychologist); "Financeiro" under "Administracao" group (owner)
- Available to both `owner` and `psychologist` perspectives

### What works
- Full records CRUD with payment status tracking
- ASAAS integration for PIX/boleto charges
- Recurring expenses with preset defaults and history tracking
- Dashboard with realized/forecast/trend data
- Patient balances and statements
- Accountant-facing reports and month closure
- Mock payment system for testing (no real money needed)
- Feature-access resolution tied to plan code

### What's broken/missing
- No real payment gateway beyond ASAAS (ASAAS is the only integrated provider)
- Mock payment endpoints are for testing only

---

## 4. WhatsApp / Chat

**Status: WORKING (Requires Evolution API setup)**

### Backend
**`/backend/app/api/whatsapp.py`** (prefix `/whatsapp`):
- `GET /whatsapp/status` -- Check WhatsApp instance connection
- `POST /whatsapp/connect` -- Create instance + return QR code
- `POST /whatsapp/disconnect` -- Logout instance
- `GET /whatsapp/templates` -- List message templates (filter by event type)
- `POST /whatsapp/templates` -- Create template
- `PUT /whatsapp/templates/{id}` -- Update template
- `DELETE /whatsapp/templates/{id}` -- Delete (default templates blocked)
- `GET /whatsapp/settings` -- Read notification preferences
- `PUT /whatsapp/settings` -- Update notification preferences
- `POST /whatsapp/webhook` -- Receive Evolution API callbacks (inbound messages + delivery status)
- `GET /whatsapp/chat/{patient_id}` -- Get chat history (paginated)
- `POST /whatsapp/chat/send` -- Send message via WhatsApp
- `GET /whatsapp/chat/unread` -- Count unread inbound messages

**`/backend/app/api/chat/main.py`** (prefix `/chat`):
- `POST /chat/` -- AI secretary chat (with crisis detection, RorschSecretary agent)

**Background jobs in `main.py`**:
- WhatsApp retry queue processor (1-minute interval)
- WhatsApp reminders checker (15-minute interval: 24h and 1h before appointments)

### Frontend
- Components: `WhatsappSettings.vue`, `PatientChat.vue`, `MessageTemplateEditor.vue`, `WhatsAppNotificationToggles.vue`, `ChatWidget.vue`
- WhatsApp settings integrated into `Settings.vue` under "WhatsApp" tab
- No standalone chat view route (chat is embedded as component)
- Webhook log available at `/admin/webhook-log`

### What works
- Full WhatsApp instance lifecycle (connect via QR, disconnect, status check)
- Message template management (5 default types: confirmacao, lembrete_24h, lembrete_1h, boas_vindas, lembrete_pagamento + custom)
- WhatsApp notification settings (confirmation, reminders, trigger moment)
- Webhook handling for inbound messages (with HMAC verification)
- Chat history with pagination
- Send messages to patients (with phone normalization + notification toggle check)
- Unread message count
- AI secretary with crisis detection
- Automated reminders via background scheduler
- Confirmation messages on appointment confirm
- Retry queue for failed messages

### Critical Blockers
- **Requires Evolution API running externally** -- WhatsApp connectivity depends on an external Evolution API instance being configured and reachable
- WhatsApp auth instance (SaaS-level) routes exist in admin.py but are for admin/owner only

---

## 5. Clinical Notes (Evolucao / Prontuario)

**Status: WORKING**

### Backend
**Clinical notes CRUD is embedded in `/backend/app/api/patients.py`** (not in the dormant `clinical_ai.py`):
- `GET /patients/{id}/evolution-notes` -- List notes for a patient
- `POST /patients/{id}/evolution-notes` -- Create note (with pgvector embedding)
- `GET /patients/evolution-notes/all` -- List all notes across all patients
- `GET /patients/evolution-notes/search` -- Semantic search (pgvector cosine similarity, top 5)
- `GET /patients/evolution-notes/{note_id}` -- Get single note
- `PUT /patients/evolution-notes/{note_id}` -- Update note (regenerates embedding)
- `DELETE /patients/evolution-notes/{note_id}` -- Delete note
- `POST /patients/{id}/ai/process-evolution` -- AI-assisted drafting

### Dedicated `clinical_ai.py` router
- **DORMANT** -- The `clinical_ai.py` API router is not mounted in main.py
- However, the `get_clinical_ai_service()` function is still importable and used by patients.py for AI features

### Frontend
- `Records.vue` -- Active route `/records`
- Navbar: "Prontuario" under "Clinica" group (psychologist)
- Available to both `owner` and `psychologist`

### What works
- Full CRUD for clinical notes with JSONB body
- pgvector-powered semantic search across all notes
- AI-assisted drafting pipeline (saves draft to `ai_drafts` table for audit)
- Notes enriched with patient names on list responses
- Embedding auto-generation and regeneration on update

### What's broken/missing
- The dedicated `clinical_ai.py` router is dormant (but the functionality is embedded in patients.py so it works)
- No standalone clinical notes API module active (by design; the routes live in patients.py)

---

## 6. Settings / Profile

**Status: WORKING (Comprehensive)**

### Backend (`/backend/app/api/psychologists.py`)
- `GET /psychologists/me` -- Get full profile (auto-creates default if missing)
- `POST /psychologists/profile` -- Update profile fields (name, phone, crp, bio, avatar, etc.)
- `GET /psychologists/settings` -- Get settings (working_hours, availability, etc.)
- `POST /psychologists/settings` -- Update settings
- `GET /psychologists/ui-preferences` -- Get UI preferences (theme, orb style, density)
- `POST /psychologists/ui-preferences` -- Update UI preferences
- `GET /psychologists/subscription` -- Get subscription info
- `POST /psychologists/me/avatar/refresh` -- Reprocess avatar sources
- `GET /psychologists/permissions` -- Get permissions (roles, is_owner)
- `GET /psychologists/me/notifications` -- Get notifications
- `GET /psychologists/me/assistant-tasks` -- List AI assistant tasks
- `POST /psychologists/me/assistant-tasks` -- Update AI assistant tasks
- `POST /psychologists/onboarding/telemetry` -- Log onboarding step

### Frontend (`/frontend/src/views/Settings.vue`)
- Route `/settings` (aliases `/ajustes`, `/configuracoes`) -- active
- 6 tabs: Perfil, Atendimento, Aparencia, IA & Motor, WhatsApp, Contratos
- Components: `AvailabilityManager.vue`, `WhatsappSettings.vue`, `MessageTemplateEditor.vue`, `WhatsAppNotificationToggles.vue`
- Available to both `owner` and `psychologist`

### What works
- Full profile editing (name, phone, CRP, bio, avatar upload/generation)
- Working hours configuration
- Availability grid management
- UI preferences (orb style, position, density)
- AI model selection (GPT-4o Mini, GPT-4o, DeepSeek V3)
- WhatsApp notification toggles and message template editing
- Therapeutic contract template management with AI drafting
- Avatar management (manual upload, auto-generate from email/WhatsApp)

---

## 7. Admin / Configuration

**Status: PARTIAL (Mostly DORMANT)**

### Backend
**Active admin routes (in `/backend/app/api/admin.py` monolithic router)**:
- `GET /admin/whatsapp/auth-instance/status` -- Check SaaS WhatsApp instance
- `POST /admin/whatsapp/auth-instance/connect` -- Connect SaaS WhatsApp
- `POST /admin/whatsapp/auth-instance/disconnect` -- Disconnect SaaS WhatsApp
- `GET /admin/whatsapp/webhook-events` -- List webhook events
- `GET /admin/system-health` (defined in main.py) -- Evolution API health status

**DORMANT admin sub-routers (all disabled 2026-05-30)**:
- `admin/subscriptions.py` -- Subscription management
- `admin/accountants.py` -- Accountant management
- `admin/prompts.py` -- Prompt management
- `admin/onboarding.py` -- Onboarding analytics
- `admin/billing.py` -- Billing matrix
- `admin/features.py` -- Feature flags
- `admin/ai_pricing.py` -- AI pricing
- `admin/branding.py` -- Branding config
- `admin/agentos.py` -- Agent ops
- `admin/overview.py` -- Admin overview
- `admin/psychologists_support.py` -- Psychologist support
- `admin/approvals.py` -- Approval tasks
- `admin/ai_tool_calls.py` -- AI tool call logs

### Frontend
**Active admin views**:
- `AdminIntegrations.vue` -- Route `/admin/integrations`
- `AdminWebhookLog.vue` -- Route `/admin/webhook-log`
- Navigation only visible in `owner` perspective

**DORMANT admin views (all commented out in router)**:
- `AdminDashboard.vue` (was at `/admin/overview`, `/admin/operations`, `/admin/integrations`, `/admin/accounting`)
- `AdminAIInsights.vue` (was at `/admin/ai`)
- `AdminBillingMatrix.vue` (was at `/admin/billing-matrix`)
- `AdminApprovalTasks.vue` (was at `/admin/approvals`)
- `AdminAIToolLogs.vue` (was at `/admin/ai-logs`)
- `AdminAgentOps.vue` (was at `/admin/agent-ops`)
- `AdminOrbStudio.vue` (was at `/admin/orb`)
- `AdminDesignSystem.vue` (was at `/admin/design-system`)
- `AdminOverview.vue`
- `AdminOperations.vue`
- `AdminOnboardingAnalytics.vue`
- `AdminAccountants.vue`

### Critical Blockers
- 13 admin sub-router modules are completely disabled
- No admin dashboard accessible
- No subscription/billing management UI
- No feature flags or prompt management UI
- No AI pricing or usage log UI
- No psychologist support tools

---

## 8. Additional DORMANT Features

The following features were disabled on 2026-05-30 as part of a system module consolidation:

| Feature | Backend | Frontend | Impact |
|---------|---------|----------|--------|
| Usage tracking | `usage.py` router disabled | `UsageStatement.vue` dormant | No AI token tracking UI |
| Patient invitations | `invitations.py` router disabled | `PatientInvitation.vue` dormant | No self-registration for patients |
| Feedback | `feedback.py` router disabled | -- | No feedback collection |
| AI endpoint | `ai.py` router disabled | -- | AI features still available via patients.py and chat/ |
| Supervision | -- (router NOT disabled, file exists) | `SupervisionHub.vue` dormant | No supervision board UI |
| Subscription view | -- | `Subscription.vue` dormant | No subscription management UI for psychologists |
| Patient perspective | -- | Entire perspective disabled | Patients cannot log in to see their own data |
| Accountant perspective | -- | Perspective routes disabled | Accountants have no frontend navigation |
| Docs | -- | `Docs.vue` dormant | No documentation browser |
| Onboarding wizard | -- | `Onboarding.vue` dormant | No setup wizard flow |
| Patient-specific views | -- | `PatientAgenda.vue`, `PatientContracts.vue`, `PatientPayments.vue`, `PatientStatement.vue` dormant | No patient self-service portal |

---

## Summary Table

| # | Feature Area | Status | Backend Routes Active | Frontend Routes Active | Key Notes |
|---|-------------|--------|----------------------|----------------------|-----------|
| 1 | Patient Management | WORKING | 12 routes | 2 routes | Full CRUD with search, trackers, AI evolution |
| 2 | Agenda / Appointments | PARTIAL | 4 routes | 1 route | Missing edit/delete for appointments; attendance router dormant |
| 3 | Finance / Billing | WORKING | 30+ routes | 1 route | Full suite incl. ASAAS, mock payments, accountant reports |
| 4 | WhatsApp / Chat | WORKING | 14 routes | Embedded in Settings | Requires Evolution API; full instance + template + messaging |
| 5 | Clinical Notes | WORKING | 7 routes (in patients.py) | 1 route | Functional CRUD with pgvector search; dedicated clinical_ai router dormant |
| 6 | Settings / Profile | WORKING | 12 routes | 1 route | 6 tabs covering all configuration needs |
| 7 | Admin / Configuration | PARTIAL | 4 routes mounted (of 18+) | 2 routes (of 15+) | 13 admin sub-routers dormant; only WhatsApp auth + webhook log active |
| 8 | Patient Self-Service | DORMANT | 0 | 0 | Invitations, patient views, patient perspective all disabled |
| 9 | Supervision | DORMANT | Router NOT disabled (file exists) | View dormant | Supervision hub exists but no route |
| 10 | SaaS Admin Tools | DORMANT | 0 | 0 | Subscriptions, accountants, prompts, billing matrix, AI logs -- all disabled |

---

## Critical Blockers for a Tester Psychologist

1. **Appointment editing/deletion** -- No route exists to edit or delete an appointment. Only status changes and patient assignment are supported.
2. **WhatsApp requires Evolution API** -- Without a running Evolution API instance, WhatsApp features (connect, send, receive, reminders) will fail. The health check system monitors this.
3. **No patient invitations** -- The invitations module is dormant. Psychologists cannot send self-registration links to patients. Patients must be manually created by the psychologist.
4. **No subscription management UI** -- The Subscription.vue route is dormant. Psychologists cannot see or manage their plan in the UI.
5. **No setup wizard (onboarding)** -- The onboarding flow is dormant. New users are sent directly to their dashboard without guidance.
6. **Admin is mostly disabled** -- 13 of 18 admin modules are disabled. No feature flags, prompt management, AI pricing, or billing matrix available in the UI.
