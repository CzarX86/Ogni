# Requirements: PsicoSecretary

**Defined:** 2026-05-19
**Core Value:** Uma psicóloga consegue gerenciar sua agenda, registrar presença de pacientes e cobrar corretamente (pacotes mensais ou consultas avulsas) com o mínimo de trabalho manual.

## v1 Requirements

Requirements for initial MVP release. Each maps to roadmap phases.

### Authentication

- [ ] **AUTH-01**: User can sign up with email and password via Supabase Auth
- [ ] **AUTH-02**: User receives email verification after signup
- [ ] **AUTH-03**: User can reset password via email link
- [ ] **AUTH-04**: JWT verification integrated with FastAPI backend
- [ ] **AUTH-05**: Mock auth available for local development

### Patients

- [ ] **PAT-01**: Psychologist can create patient with name, contact, and clinical info
- [ ] **PAT-02**: Psychologist can edit patient details
- [ ] **PAT-03**: Psychologist can archive/deactivate patient (soft delete)
- [ ] **PAT-04**: Patient list with search and filter
- [ ] **PAT-05**: Patient data isolated by `psychologist_id` FK + RLS

### Appointments

- [ ] **APT-01**: Psychologist can view calendar with appointments
- [ ] **APT-02**: Psychologist can create appointment slots
- [ ] **APT-03**: Psychologist can schedule patient into slot
- [ ] **APT-04**: Psychologist can cancel appointment
- [ ] **APT-05**: Appointment status workflow: agendado → confirmado → realizado → cancelado

### Attendance & Billing

- [ ] **ATT-01**: Psychologist can register patient attendance per session
- [ ] **ATT-02**: System calculates amount to charge (monthly packages + single sessions)
- [ ] **ATT-03**: Financial tracking with payment history and status
- [ ] **ATT-04**: Integration with ASAAS payment gateway (boleto, cartão, Pix)

### WhatsApp

- [ ] **WPP-01**: Automatic appointment confirmation via WhatsApp (Evolution API)
- [ ] **WPP-02**: Automatic appointment reminders via WhatsApp
- [ ] **WPP-03**: Psychologist-patient text communication via WhatsApp
- [ ] **WPP-04**: Approved message templates for notifications

### Multi-tenant

- [ ] **MTN-01**: All tables include `psychologist_id` FK
- [ ] **MTN-02**: Row Level Security (RLS) active on all tables, no exceptions

### Infra

- [ ] **INF-01**: Supabase CLI + Docker running locally for development
- [ ] **INF-02**: Complete Firestore collections inventory with dead code triage
- [ ] **INF-03**: PostgreSQL schema modeled from Firestore collections
- [ ] **INF-04**: PGMQ for async processing (ASAAS webhooks, WhatsApp, retries)

### Backend Migration

- [ ] **BCK-01**: Firebase Auth endpoints migrated to Supabase Auth (login, register, reset)
- [ ] **BCK-02**: Firestore read/write migrated to PostgreSQL via supabase-py
- [ ] **BCK-03**: Firebase Admin SDK fully removed from backend

### Frontend Migration

- [ ] **FNT-01**: Firebase SDK replaced with @supabase/supabase-js for auth
- [ ] **FNT-02**: Frontend never uses Supabase JS client directly for mutations (only via backend API)

---

## v2 Requirements

Deferred to post-MVP. Tracked but not in current roadmap.

### AI Features

- **AI-01**: AI pre-consultation report (resumo do paciente antes da sessão)
- **AI-02**: AI post-consultation summary (resumo da sessão)
- **AI-03**: Crisis detection in WhatsApp messages
- **AI-04**: Specialized AI agents (financeiro, clínico, scheduling)

### Patient Experience

- **PAT-V2-01**: Patient PWA (área do paciente via web)
- **PAT-V2-02**: Patient self-scheduling

### Extended Features

- **FIN-V2-01**: Automated billing (cobrança automática por pacote)
- **FIN-V2-02**: Financial dashboard (métricas e relatórios)
- **CLI-01**: Contract management (contratos e termos)
- **CLI-02**: Accountant portal
- **CLI-03**: Vacation/absence management
- **SUP-01**: Clinical supervision between psychologists
- **SUP-02**: Dynamic clinical trackers (métricas customizadas por paciente)

### SaaS

- **SAAS-01**: Multi-tenant onboarding flow
- **SAAS-02**: Patient invitations system
- **SAAS-03**: Per-tenant billing and metrics
- **SAAS-04**: Platform admin dashboard

---

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Native mobile app (iOS/Android) | Web-first. PWA suficiente para MVP |
| Social login (Google, Apple, etc.) | Email/password suficiente. Sem demanda para OAuth no MVP |
| Real-time collaboration | Single psychologist MVP. Não necessário |
| Telehealth/video consultation | Fora do escopo. Foco em gestão de consultório presencial |
| Insurance billing | Mercado brasileiro de psicologia é majoritariamente particular |
| E-prescribing | Psicólogos não prescrevem medicação |
| Multi-provider WhatsApp | Evolution API é o padrão definido |
| Data migration from legacy | Sistema não está em produção. Sem dados reais para migrar |
| Patient-to-patient features | Não é rede social |
| Collaborative/shared notes | Single psychologist. Privacidade simplificada |

---

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| AUTH-01 | Fase 1: Fundação Supabase + Auth + Inventário | Pending |
| AUTH-02 | Fase 1 | Pending |
| AUTH-03 | Fase 1 | Pending |
| AUTH-04 | Fase 1 | Pending |
| AUTH-05 | Fase 1 | Pending |
| PAT-01 | Fase 1 | Pending |
| PAT-02 | Fase 1 | Pending |
| PAT-03 | Fase 1 | Pending |
| PAT-04 | Fase 1 | Pending |
| PAT-05 | Fase 1 | Pending |
| INF-01 | Fase 1 | Pending |
| INF-02 | Fase 1 | Pending |
| INF-03 | Fase 1 | Pending |
| INF-04 | Fase 1 | Pending |
| BCK-01 | Fase 1 | Pending |
| BCK-02 | Fase 1 | Pending |
| BCK-03 | Fase 1 | Pending |
| FNT-01 | Fase 1 | Pending |
| FNT-02 | Fase 1 | Pending |
| MTN-01 | Fase 1 | Pending |
| MTN-02 | Fase 1 | Pending |
| APT-01 | Fase 2: MVP Core | Pending |
| APT-02 | Fase 2 | Pending |
| APT-03 | Fase 2 | Pending |
| APT-04 | Fase 2 | Pending |
| APT-05 | Fase 2 | Pending |
| ATT-01 | Fase 2 | Pending |
| ATT-02 | Fase 2 | Pending |
| ATT-03 | Fase 2 | Pending |
| ATT-04 | Fase 2 | Pending |
| WPP-01 | Fase 3: Mensageria WhatsApp | Pending |
| WPP-02 | Fase 3 | Pending |
| WPP-03 | Fase 3 | Pending |
| WPP-04 | Fase 3 | Pending |
| AI-01 through SUP-02 | Fase 4: Migração Funcionalidades Existentes | Pending |
| SAAS-01 through SAAS-04 | Fase 5: Multi-tenant SaaS | Future |
