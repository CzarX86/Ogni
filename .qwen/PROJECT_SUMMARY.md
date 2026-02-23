# Project Summary — PsicoSecretary (Ogni)

## 🎯 Project Overview

**PsicoSecretary** (codename: **Ogni**) is a multi-tenant SaaS platform for psychotherapy practice management. It covers the complete therapeutic lifecycle: **Before → During (future) → After** consultation, with integrated AI assistance (RorschAI), financial management, and patient engagement tools.

**Repository**: `/Users/juliocezar/Dev/personal/PsicoSecretary`

---

## 🏗️ Architecture

### Tech Stack

| Component | Technology |
|-----------|------------|
| **Frontend** | Vue 3 + TypeScript + Vite + TailwindCSS 4 + reka-ui |
| **Backend** | Python 3.10 + FastAPI + Poetry |
| **Database** | Firestore (Firebase) |
| **AI/LLM** | OpenAI API + Agno framework |
| **WhatsApp** | Evolution API (evoapicloud/evolution-api:v2.3.7) |
| **Hosting** | Firebase Hosting (Frontend) + Google Cloud Run (Backend) |
| **Local Dev** | Docker Compose (Evolution API, PostgreSQL, Redis) |

### System Components

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Web App        │     │  PWA Paciente   │     │  Portal Contador│
│  (Terapeuta)    │     │  (Mobile)       │     │                 │
└────────┬────────┘     └────────┬────────┘     └────────┬────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │   Backend API (FastAPI) │
                    │   - Agenda & Policies   │
                    │   - Finance             │
                    │   - Clinical + IA       │
                    │   - Chat & WhatsApp     │
                    │   - Supervision         │
                    └────────────┬────────────┘
                                 │
         ┌───────────────────────┼───────────────────────┐
         │                       │                       │
┌────────▼────────┐    ┌────────▼────────┐    ┌────────▼────────┐
│   Firestore     │    │  Evolution API  │    │  AI Services    │
│   (Database)    │    │  (WhatsApp)     │    │  (OpenAI/Gemini)│
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

---

## 📁 Project Structure

```
PsicoSecretary/
├── backend/
│   ├── app/
│   │   ├── api/              # REST endpoints (20+ routers)
│   │   ├── agents/           # AI agent orchestrator + tools
│   │   ├── models/           # Pydantic schemas
│   │   └── services/         # Business logic, WhatsApp, AI, etc.
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── components/       # UI components (agenda, assistant, finance, etc.)
│   │   ├── views/            # Page views (30+ screens)
│   │   ├── composables/      # Vue composables (auth, UI preferences, etc.)
│   │   ├── services/         # API client, Firebase, clientStorage
│   │   ├── router/           # Vue Router config
│   │   └── docs/             # In-app documentation
│   └── tests/
├── docs/                     # Comprehensive documentation (15+ specs)
├── design-system/            # UI design tokens and guidelines
├── docker/                   # Docker configurations
└── .firebase-data/           # Local emulator data
```

---

## 🎯 Current State (MVP Operational)

### ✅ Completed Features

#### 1. **Agenda & Policy Engine**
- 4 slot states: `free`, `occupied`, `blocked`, `flexible`
- Automated confirmation D-1 (24h before)
- Policy templates for cancellation, rescheduling, billing, vacation
- Patient vacation management with auto-cancellation

#### 2. **Financial Management**
- Two pricing models: **Pacote** (monthly fixed) and **Avulso** (per-session)
- Base price + temporal discounts with expiry alerts
- Payment tracking, pending sessions, trend charts
- Invoice generation and tax reports

#### 3. **Onboarding & Contracts**
- Email invitation system
- Electronic signature with evidence capture (IP, UserAgent, Fingerprint)
- Contract clause acceptance tracking
- Multi-version contract management

#### 4. **WhatsApp Integration**
- Evolution API v2.3.7 integration
- Outbox system with retry queue (configurable intervals)
- Message status tracking (pending_ack, delivered, read, dead_letter)
- Webhook support for inbound messages

#### 5. **AI Assistant (RorschAI)**
- Pre-consultation reports (history, contracts, diary entries)
- Post-consultation draft expansion (audio/text → formal notes)
- Dynamic tracker generation from therapeutic contracts
- Human-in-the-loop approval workflow

#### 6. **Supervision Hub** (MVP 1.1)
- Supervisor catalog with visibility consent
- Structured, anonymized case submissions (PII blocking)
- Per-request chat between supervisor/supervisee
- Slot negotiation using agenda `free/flexible` states
- WhatsApp reminders (D-1, H-1) with in-app fallback

#### 7. **Multi-Role Dashboards**
- Therapist Dashboard
- Patient Dashboard (PWA)
- Psychologist Dashboard
- Accountant Affiliate Dashboard
- Admin Dashboard (AI insights, billing matrix, approval tasks)

#### 8. **UI/UX**
- "Soft Modern" design system (Warm Paper palette)
- Neumorphic components with 3 density presets
- Glassmorphism effects
- Bento grid layouts
- Orb branding integration

---

## 🚧 Next Steps & Priorities

### Immediate (Sprint Current)

1. **AgentOS Integration**
   - Complete attachment of agent actions to appointments
   - Finalize job queue processing for AI actions
   - Add admin UI for agent operations monitoring

2. **Email Service**
   - Implement invitation email delivery
   - Add email notifications for contract signatures
   - Configure SMTP/SES for production

3. **Testing Infrastructure**
   - Set up Vitest for frontend (config exists, needs tests)
   - Add Playwright E2E tests for critical flows
   - Achieve 80%+ coverage on core services

### Short-term (Next 2-4 Weeks)

1. **AI Enhancements**
   - Streaming IA for real-time consultation insights
   - RAG pipeline for guideline documents (Markdown → embeddings)
   - Multi-agent orchestration by therapeutic approach

2. **Supervision MVP Completion**
   - Manual reminder processing endpoint (`POST /supervision/reminders/process-due`)
   - WhatsApp event ACK tracking and dead-letter handling
   - Fallback notification system validation

3. **Production Hardening**
   - Health check dashboard for Evolution API, PostgreSQL, Redis
   - Alert system for memory/CPU/disk usage (>90% threshold)
   - Automated backup verification

### Medium-term (1-3 Months)

1. **During-Consultation Features**
   - Real-time insight streaming
   - Voice dictation integration
   - Session timer and note-taking shortcuts

2. **Analytics & Reporting**
   - Aggregated insights (anonymized) for multi-therapist clinics
   - Patient progress tracking with visualizations
   - Financial forecasting and revenue analytics

3. **Mobile PWA Enhancements**
   - Offline support for diary/trackers
   - Push notifications (Web Push API)
   - Install prompt and app shell optimization

---

## 📋 Milestones & Roadmap

### Phase 1: MVP Operational ✅ (Current)
- [x] Agenda with 4 states + confirmation D-1
- [x] Financial: Pacote/Avulso, discounts, alerts
- [x] Onboarding: Email invite + e-signature
- [x] WhatsApp integration (Evolution API)
- [x] Basic AI: Pre/post consultation reports
- [x] Supervision catalog + structured requests

### Phase 2: AI-Powered Clinic 🔄 (In Progress)
- [ ] RAG pipeline for therapeutic guidelines
- [ ] Multi-agent specialization (TCC, Jungian, etc.)
- [ ] Real-time consultation insights (streaming)
- [ ] Voice-to-text session notes
- [ ] Automated tracker updates from diary entries

### Phase 3: Communication & Governance 📅 (Planned)
- [ ] Triage chatbot with crisis detection
- [ ] Emergency protocol escalation (CVV integration)
- [ ] Enhanced micro-animations and tooltips
- [ ] Role-based permission refinement

### Phase 4: Scale & Insights 📅 (Future)
- [ ] Federated analytics (anonymized cross-clinic insights)
- [ ] Predictive no-show modeling
- [ ] Automated billing reconciliation
- [ ] White-label customization for clinics

---

## 🔑 Key Technical Decisions

| Decision | Rationale |
|----------|-----------|
| **Firestore over PostgreSQL** | Flexible schema for multi-tenant, real-time sync, offline PWA support |
| **Evolution API (not atendai)** | Active maintenance (atendai abandoned since v2.2.3) |
| **Vue 3 + Composition API** | Better TypeScript integration, reusable composables |
| **TailwindCSS 4** | Native Vite integration, CSS-first configuration |
| **Agno for AI agents** | Lightweight, Pythonic, supports multiple LLM providers |
| **Human-in-the-loop AI** | Clinical safety: all AI output requires therapist approval |

---

## 🛡️ Security & Compliance

- **LGPD Compliance**: Data encryption at rest/in transit, audit logs, data minimization
- **Multi-tenant Isolation**: Strict tenant_id filtering on all queries
- **RBAC**: Role-based access control (Therapist, Patient, Accountant, Admin)
- **Contract Evidence**: IP, UserAgent, Fingerprint captured on signature
- **PII Blocking**: Automatic redaction in supervision requests

---

## 🧪 Testing Strategy

### Critical Test Cases (MVP)

| ID | Test | Expected Result |
|----|------|-----------------|
| TC-01 | Schedule rescheduling on blocked day | Should fail |
| TC-02 | D-1 confirmation for 14h appointment | Sent correctly |
| TC-04 | Onboarding flow (invite → sign → active) | Status changes to `ativo` |
| TC-08 | Pre-consultation report includes diary | Last week entries appear |
| TC-13 | Supervision request with PII | Blocked by backend |
| TC-16 | Confirm overlapping supervision slot | Should fail |

### Acceptance Criteria
- [ ] PWA accessible on mobile without cache errors
- [ ] Tenant A cannot see Tenant B data
- [ ] Structured logs for all financial events
- [ ] AI draft expansion < 10 seconds average

---

## 🚀 Deployment

### Local Development
```bash
# Full stack with emulators
pnpm dev:emulator

# Frontend + Backend (mock auth)
pnpm dev

# Frontend + Backend (real auth)
pnpm dev:full
```

### Production
- **Frontend**: Firebase Hosting (`pnpm deploy:frontend`)
- **Backend**: Google Cloud Run via Docker (`pnpm deploy:backend`)
- **Evolution API**: Docker Compose on VPS (187.77.35.74)
- **Health Checks**: Cron job every 30 minutes with WhatsApp alerts

---

## 📊 Key Metrics to Monitor

| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| AI Draft Latency | < 10s | > 15s |
| WhatsApp Delivery Rate | > 95% | < 90% |
| D-1 Confirmation Send Rate | 100% | < 98% |
| Tenant Data Isolation | 100% | Any breach |
| System Uptime | > 99.5% | < 99% |

---

## 📚 Documentation Index

| Document | Purpose |
|----------|---------|
| `docs/BRD.md` | Business Requirements Document |
| `docs/SRS.md` | Software Requirements Specification |
| `docs/ARCHITECTURE.md` | System Architecture Overview |
| `docs/DATA_MODEL.md` | Database Schema & Entities |
| `docs/AI_SPEC.md` | AI Component Specifications |
| `docs/ROADMAP.md` | Product Roadmap |
| `docs/RUNBOOK.md` | Operational Runbook |
| `docs/TEST_PLAN.md` | Testing Strategy & Cases |
| `docs/SUPERVISION_MVP.md` | Supervision Feature Spec |
| `DESIGN_SYSTEM.md` | UI Design Guidelines |
| `DEPLOY_README.md` | VPS Deployment Instructions |

---

## 🔧 Recent Changes (Last Commit)

**Commit**: `817bfd1` - "Adicionar animações premium na home"

**Active Development Areas**:
- AI Agent Engine enhancements (tools, prompts, memory)
- WhatsApp service improvements (retry logic, error handling)
- Frontend UI refinements (density controls, orb branding)
- Supervision hub implementation
- AgentOS integration for automated actions

---

## 📞 Key Contacts & Resources

- **Repository**: Local at `/Users/juliocezar/Dev/personal/PsicoSecretary`
- **Production VPS**: 187.77.35.74 (Evolution API)
- **Firebase Project**: gestio-digital
- **Admin Credentials**: See `.env.example` files

---

## ⚠️ Known Issues & Technical Debt

1. **Tooling**: Some AI agent tools need refactoring for consistency
2. **Testing**: Frontend test infrastructure exists but lacks test coverage
3. **Documentation**: Some API endpoints lack OpenAPI specs
4. **Error Handling**: WhatsApp retry logic needs better dead-letter visibility
5. **Performance**: Large tenant queries may need pagination optimization

---

## 🎯 Success Metrics (Q1 2026)

- [ ] 10+ active therapists on platform
- [ ] < 5% no-show rate (with D-1 confirmation)
- [ ] 80%+ AI draft approval rate (therapist accepts AI expansions)
- [ ] Zero data isolation breaches
- [ ] < 2% WhatsApp delivery failure rate

---

**Last Updated**: 2026-02-22  
**Status**: MVP Operational → AI Enhancement Phase
