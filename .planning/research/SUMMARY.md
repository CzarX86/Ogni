# Research Summary: PsicoSecretary Supabase Migration

**Date:** 2026-05-19
**Synthesized from:** STACK.md, FEATURES.md, ARCHITECTURE.md, PITFALLS.md

## Stack Highlights
- **Backend**: supabase-py v2.28.0, httpx para ASAAS, pgmq para filas
- **Frontend**: @supabase/supabase-js v2.x, tipos gerados via CLI
- **Dev**: Supabase CLI + Docker (OrbStack no macOS)
- **Auth**: PKCE flow, email/password, JWT verification no FastAPI
- **Queue**: PGMQ (PostgreSQL-native) — zero infra externa

## Key Architecture Decisions
- One-shot direct migration (sem DataAdapter, sem dual-write) — sistema não está em produção
- Pure Supabase Auth (substitui Firebase Auth completamente desde o dia 1)
- Service role no backend, RLS em todas as tabelas como defesa em profundidade
- PGMQ para processamento assíncrono (ASAAS webhooks, WhatsApp, retries)
- Frontend nunca usa Supabase JS client direto para mutações

## Critical Pitfalls
1. RLS com zero policies = silent deny (0 rows, sem erro)
2. RLS UPDATE sem WITH CHECK = bypass de isolamento
3. NoSQL arrays → JSONB sem normalização
4. ASAAS webhook sem idempotência
5. Dados clínicos + cobrança no mesmo schema
6. service_role em background jobs sem filtro tenant
7. Sem infra de consentimento LGPD

## Feature Priorities
- **P1 (Fase 1)**: Auth, Patients, Schema, RLS
- **P2 (Fase 2)**: Appointments, Billing, ASAAS
- **P3 (Fase 3)**: WhatsApp notifications
- **Post-MVP**: AI agents, patient PWA, supervision
