# Features Research: Psychology Practice Management

**Date:** 2026-05-19
**Confidence:** HIGH

## Table Stakes (12 features — must have or users leave)

| # | Feature | Complexity | Dependencies |
|---|---------|-----------|--------------|
| 1 | Patient CRUD (cadastro, edição, arquivamento) | Medium | Auth, Schema |
| 2 | Appointment scheduling (calendário, slots) | High | Patients, Schema |
| 3 | Appointment status workflow (agendado → confirmado → realizado → cancelado) | Medium | Appointments |
| 4 | Session notes (notas clínicas por consulta) | Medium | Patients, Appointments |
| 5 | Financial tracking (histórico de cobranças, status) | High | Appointments, ASAAS |
| 6 | Payment gateway integration (ASAAS: boleto, cartão, Pix) | High | Financial |
| 7 | WhatsApp notifications (confirmação, lembrete) | High | Appointments, Evolution API |
| 8 | LGPD compliance (consent, data access, deletion) | Medium | Auth, Schema |
| 9 | Multi-tenant data isolation (psychologist_id + RLS) | Medium | Auth, Schema |
| 10 | Authentication (login/registro/reset) | Low | Supabase Auth |
| 11 | Patient list with search/filter | Low | Patients |
| 12 | Psychologist profile/settings | Low | Auth |

## Differentiators (14 features — competitive advantage)

| # | Feature | Complexity | Phase |
|---|---------|-----------|-------|
| 1 | AI pre-consultation report (resumo do paciente antes da sessão) | High | Pós-MVP |
| 2 | AI post-consultation summary (resumo da sessão) | High | Pós-MVP |
| 3 | Policy engine (regras de comunicação automática) | Medium | Pós-MVP |
| 4 | Automated billing (cobrança automática por pacote) | Medium | Pós-MVP |
| 5 | Patient PWA (área do paciente via web) | High | Pós-MVP |
| 6 | Crisis detection (detecção de urgência em mensagens) | High | Pós-MVP |
| 7 | Clinical supervision (supervisão entre psicólogos) | Medium | Pós-MVP |
| 8 | Dynamic clinical trackers (métricas customizadas por paciente) | Medium | Pós-MVP |
| 9 | Specialized AI agents (financeiro, clínico, scheduling) | High | Pós-MVP |
| 10 | Contract management (contratos e termos) | Low | Pós-MVP |
| 11 | Accountant portal (acesso para contador) | Low | Pós-MVP |
| 12 | Financial dashboard (métricas e relatórios) | Medium | Pós-MVP |
| 13 | WhatsApp conversation automation | Medium | Fase 3 |
| 14 | Vacation/absence management | Low | Pós-MVP |

## Anti-Features (10 items — deliberately NOT building)

| # | Feature | Reason |
|---|---------|--------|
| 1 | Native mobile app | Web-first. PWA suficiente para MVP. |
| 2 | Real-time collaboration | Single psychologist MVP. Não necessário. |
| 3 | Social login (Google, etc.) | Email/password suficiente. Complexidade extra sem demanda. |
| 4 | Multi-provider WhatsApp | Evolution API é o padrão. |
| 5 | Telehealth/video consultation | Fora do escopo. Foco em gestão de consultório presencial. |
| 6 | Insurance billing | Mercado brasileiro de psicologia é majoritariamente particular. |
| 7 | E-prescribing | Psicólogos não prescrevem medicação. |
| 8 | Data migration from legacy | Sistema não está em produção. |
| 9 | Collaborative/shared notes | Single psychologist. Privacidade simplificada. |
| 10 | Patient-to-patient features | Não é rede social. |

## Feature Dependency Graph

```
Auth (base)
 ├─→ Patient CRUD
 │    └─→ Patient List/Search
 ├─→ Appointment Scheduling
 │    ├─→ Status Workflow
 │    ├─→ Session Notes
 │    └─→ WhatsApp Notifications
 ├─→ Financial Tracking
 │    └─→ Payment Gateway (ASAAS)
 │         └─→ Automated Billing
 └─→ Multi-tenant Isolation (built-in via RLS)
```

## MVP Recommendation (Fase 1 + Fase 2)

**Priority 1 (Fase 1):** Auth + Patients + Schema base + Multi-tenant RLS
**Priority 2 (Fase 2):** Appointments + Status workflow + Attendance + Billing + ASAAS
**Priority 3 (Fase 3):** WhatsApp notifications + Templates
**Post-MVP:** AI features, patient PWA, supervision, accountant portal

### Competitor Context (Brazilian Market)
- **PsicoManager**: R$ 49-99/mês, foco em agendamento
- **PsiFlow**: Foco em prontuário eletrônico
- **iClinic**: Foco multi-especialidade médica
- **Diferencial PsicoSecretary**: AI agents + WhatsApp automation + cobrança integrada ASAAS
