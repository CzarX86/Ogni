---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: Phase 4 Complete + Auth Hardening
last_updated: "2026-06-02T15:20:19.076Z"
progress:
  total_phases: 5
  completed_phases: 3
  total_plans: 29
  completed_plans: 23
  percent: 60
---

# State: PsicoSecretary

**Project Reference:** .planning/PROJECT.md (updated 2026-05-19)

**Core value:** Uma psicóloga consegue gerenciar sua agenda, registrar presença de pacientes e cobrar corretamente (pacotes mensais ou consultas avulsas) com o mínimo de trabalho manual.

**Current focus:** Phase 5 — Multi-tenant SaaS (next)

## Phase Status

| Phase | Status | Started | Completed |
|-------|--------|---------|-----------|
| Fase 1: Fundação Supabase + Auth + Inventário | Complete | 2026-05-19 | 2026-05-19 |
| Fase 2: MVP Core | Complete | 2026-05-19 | 2026-05-27 |
| Fase 3: Mensageria WhatsApp | Complete | 2026-05-28 | 2026-05-29 |
| Fase 4: Migração Funcionalidades Existentes | Complete | 2026-05-29 | 2026-05-29 |
| Fase 5: Multi-tenant SaaS | Future | — | — |

## Active Branch

`gsd/v1.0-milestone`

## Recent Decisions

| Decision | Date | Outcome |
|----------|------|---------|
| Direct one-shot migration | 2026-05-19 | Approved |
| Multi-tenant schema from day 1 | 2026-05-19 | Approved |
| Supabase local first development | 2026-05-19 | Approved |
| ASAAS as payment gateway | 2026-05-19 | Approved |
| Phase 3: Mensageria WhatsApp (14 decisions) | 2026-05-28 | Approved |
| Phase 4: Migração Funcionalidades Existentes (4 decisions) | 2026-05-29 | Approved |

## Phase 3 Deliverables

| Plan | Wave | Objective | Status |
|------|------|-----------|--------|
| 03-01 | 1 | Schema + Dispatcher Migration [BLOCKING] | Complete |
| 03-02 | 2 | Backend APIs: Webhook, Chat, Templates, Settings | Complete |
| 03-03 | 3 | Confirmation Trigger + Reminder Scheduler | Complete |
| 03-04 | 3 | Frontend Services + Composables | Complete |
| 03-05 | 4 | Frontend Components + Views | Complete |

## Open Risks

1. RLS silent-deny on zero policies — requires disciplined policy creation
2. ASAAS webhook idempotency — must implement before production
3. LGPD consent infrastructure — needed before handling real patient data
4. Evolution API webhook em localhost — precisa de ngrok ou tunnel para desenvolvimento
5. Rate limiter ainda usa Firestore — postergado para fase futura
6. `db reset` wipeia todos os usuários — usar `scripts/create_dev_user.py` para recriar owner
7. Custom JWT (WhatsApp OTP) sem refresh token — 24h TTL fixo, sem revogação. Migrar para Supabase Auth nativo com refresh tokens no futuro
8. `psychologists` table sem coluna `role` — role resolution depende exclusivamente de bootstrap emails + JWT app_metadata. Adicionar coluna `role` no futuro para sistema de permissões adequado

## Phase 4 Deliverables

| Plan | Wave | Objective | Status |
|------|------|-----------|--------|
| 04-01 | 1 | Schema Foundation: migrations + embedding service | Complete |
| 04-02 | 2 | Invitations: data layer swap | Complete |
| 04-03 | 2 | Finance Core: finance.py + billing + mock_payments | Complete |
| 04-04 | 2 | Clinical Notes + pgvector: pipeline, search, Records.vue | Complete |
| 04-05 | 2 | Supervision: data layer swap + SupervisionHub.vue | Complete |
| 04-06 | 2 | Admin Refactoring: 13 sub-routers | Complete |
| 04-07 | 2 | Services Migration: 7 AI service files | Complete |
| 04-08 | 3 | AI Agents + Frontend: 11 files migrated | Complete |
| 04-09 | 4 | FirebaseService Removal + Cleanup | Complete |

## Next Action

Fase 5: Multi-tenant SaaS. Próximo: `/gsd:discuss-phase 5` ou `/gsd:plan-phase 5`.

## Auth Hardening (2026-06-01)

Debug sessions resolvidos e fixes aplicados:

| Debug | Root Cause | Fix |
|-------|-----------|-----|
| verify-code-500-create-user | Trigger handle_new_user() quebrava com email=NULL (WhatsApp). Fallback schema("auth") retornava 406. UUID aleatório quebrava JWT. | Migration 00025: email nullable, COALESCE, find_user_by_phone() RPC. auth_public.py: RPC fallback + logging. |
| psychologist-email-empty | Pydantic EmailStr rejeita '' do banco. WhatsApp users sem email. | Migration 00026: nullif() no trigger. schemas.py: field_validator email. psychologists.py: _sanitize helper. |
| ui-preferences-401 | Local Supabase assina JWT com ES256, backend só validava HS256. | auth.py: JWKS fetch + ES256/RS256 verification + kid cache. |
| integrations-qrcode-not-loading | AUTH_WHATSAPP_INSTANCE_NAME não configurada no .env. | Variável adicionada ao .env. |
| verify-code-authUser-undefined | Mesma causa raiz do 500. authUser undefined = JWT sub aleatório não batia com psychologists.id. | Resolvido pelo fix do 500. |

Migrations novas:

- `00025_fix_whatsapp_auth_trigger.sql` — nullable email + COALESCE + find_user_by_phone RPC
- `00026_fix_handle_new_user_empty_email.sql` — nullif() para evitar '' no email

Scripts novos:

- `scripts/create_dev_user.py` — recria owner user após db reset

Intel files:

- `.planning/intel/auth-system.md` — arquitetura completa de auth
- `.planning/intel/database-triggers.md` — triggers e fragilidades
- `.planning/intel/failure-patterns.md` — padrões de falha conhecidos
- `.planning/intel/architecture.md` — arquitetura full-stack

---
*Last updated: 2026-06-02 after auth hardening*
