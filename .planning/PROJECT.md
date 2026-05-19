# PsicoSecretary

## What This Is

Sistema de gestão para psicólogas clínicas que automatiza agenda, acompanhamento de pacientes,
cobrança e comunicação via WhatsApp. Atualmente em migração de Firebase/Firestore para Supabase
como plataforma completa (Auth, PostgreSQL, Storage, Realtime). MVP focado em 1 psicóloga com
múltiplos pacientes, evoluindo para SaaS multi-tenant.

## Core Value

Uma psicóloga consegue gerenciar sua agenda, registrar presença de pacientes e cobrar corretamente
(pacotes mensais ou consultas avulsas) com o mínimo de trabalho manual.

## Requirements

### Validated

- ✓ Firebase Authentication com WhatsApp OTP fallback — existente
- ✓ Agentes de IA (Agno 2.4.7) para secretária, clínico, financeiro, scheduling — existente
- ✓ Integração Evolution API para WhatsApp — existente
- ✓ Sistema de convites para pacientes — existente
- ✓ Notas de evolução clínica — existente
- ✓ Registros financeiros e despesas recorrentes — existente
- ✓ Supervisão clínica — existente

### Active

- [ ] Substituir Firebase Auth por Supabase Auth (email/password)
- [ ] Migrar Firestore → PostgreSQL com schema multi-tenant (`psychologist_id` FK + RLS)
- [ ] CRUD de pacientes com relação 1:n para psicóloga
- [ ] Gestão de agenda: visualização, slots, agendamento, cancelamento
- [ ] Registro de presença em consultas
- [ ] Cálculo de cobrança: pacotes mensais e consultas avulsas
- [ ] Integração com gateway de pagamento ASAAS
- [ ] Confirmação automática de consulta via WhatsApp
- [ ] Lembretes automáticos de consulta
- [ ] Comunicação autônoma psicóloga-paciente via WhatsApp

### Out of Scope

- Migração de dados existentes — sistema ainda não está em produção
- OAuth / login social no MVP — email/password suficiente
- App mobile nativo — web-first
- Múltiplos providers de WhatsApp — Evolution API é o padrão
- Real-time collaboration — postergado

## Context

Projeto brownfield em migração. Stack atual:
- **Backend:** Python 3.10+ / FastAPI 0.128 / Uvicorn, Firebase Admin SDK, Agno 2.4.7 (agentes IA)
- **Frontend:** Vue 3.5 / TypeScript 5.9 / Vite 7.2 / Tailwind 4.1 / Firebase SDK 12.8 / Reka UI
- **Banco atual:** Firebase Firestore (NoSQL, documentos)
- **Deploy atual:** Google Cloud Run (backend) + Firebase Hosting (frontend)
- **Integrações:** OpenAI, DeepSeek, Evolution API (WhatsApp), Cloudflare Turnstile

Alerta de qualidade do codebase existente:
- `admin.py` monolítico com 3500+ linhas e 114 funções
- 46+ blocos `except Exception:` puros engolindo erros
- Cobertura de testes crítica (8 arquivos para ~64K linhas)
- Sem rate limiting, sem observabilidade integrada

## Constraints

- **Tech stack:** Supabase como plataforma completa (Auth + PostgreSQL + Storage + Realtime)
- **Gateway pagamento:** ASAAS (boleto, cartão, Pix)
- **WhatsApp:** Evolution API (já integrada)
- **Multi-tenant:** Schema deve incluir `psychologist_id` FK + RLS desde o dia 1
- **Desenvolvimento:** Supabase local via CLI + Docker; projeto cloud apenas quando MVP funcional
- **Timeline:** MVP funcional com 1 psicóloga antes de evoluir para SaaS multi-tenant
- **Compatibilidade:** Backend Python/FastAPI e frontend Vue/Vite mantidos
- **Segurança:** RLS em todas as tabelas, sem exceções

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Direct migration (One-shot) | Sistema não está em produção; migração direta evita complexidade de DataAdapters e Dual Auth | — Approved |
| Multi-tenant schema from day 1 | `psychologist_id` FK + RLS mesmo com 1 psicóloga, evita retrabalho | — Approved |
| Supabase local first | CLI + Docker para dev; cloud só após MVP funcional | — Approved |
| Zero production data migration | Sistema não está em prod, sem usuários/dados reais para migrar | — Approved |
| ASAAS como gateway | Boleto, cartão e Pix; adequado para mercado brasileiro | — Approved |
| Frontend mantido (Vue/Vite) | Sem reescrita de frontend, apenas adaptação de SDKs | — Approved |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-05-19 after initialization*
