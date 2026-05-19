# Stack Research: PsicoSecretary Supabase Migration

**Date:** 2026-05-19
**Confidence:** HIGH

## Core Platform

### Supabase (Local Development)
- **Supabase CLI**: `brew install supabase/tap/supabase` → `supabase init` → `supabase start`
- **Docker runtime**: OrbStack recomendado sobre Docker Desktop (macOS)
- Stack local: PostgreSQL 15, Auth (GoTrue), Storage, Realtime, Studio em `localhost:54323`

### Backend SDK: supabase-py
- **Package**: `pip install supabase` (v2.28.0, Fev 2026)
- **NOT** `supabase-py` — removido do PyPI Fev 2025, é um pacote diferente
- **v3.0.0a1** alpha disponível (Abr 2026) mas pré-release — evitar para MVP
- Uso: `create_client(url, service_role_key)` no backend FastAPI

### Frontend SDK: @supabase/supabase-js
- **Package**: `npm install @supabase/supabase-js` (v2.x)
- **Types**: `supabase gen types typescript --local > frontend/src/types/supabase.ts`
- Uso: `createClient<Database>(url, anon_key)` com tipos gerados

## Security

### Auth: PKCE Flow
- Frontend: `signInWithPassword()` → JWT no header `Authorization: Bearer <token>`
- Backend: `supabase.auth.get_user(token)` para verificar JWT
- Auth Hook injeta `psychologist_id` nos claims do token
- Sem OAuth/social login no MVP — email/password suficiente

### RLS Pattern
- Toda tabela: `psychologist_id = auth.uid()` como policy padrão
- Backend com `service_role` key (bypass RLS)
- RLS ativado em todas as tabelas independente de service_role
- Índices em `psychologist_id` em todas as tabelas

## Integrations

### ASAAS (Pagamentos)
- Via `httpx.AsyncClient()` no backend FastAPI
- Webhooks para confirmação de pagamento (Pix, boleto, cartão)
- Evitar `asaas-sdk` até verificação de estabilidade

### Evolution API (WhatsApp)
- Manter integração existente
- Disparo via Supabase Database Webhooks (`pg_net`) ou FastAPI `BackgroundTasks`
- Sem n8n necessário para MVP

### PGMQ (Message Queue)
- PostgreSQL-backed message queue para processamento assíncrono
- Substitui Redis/RabbitMQ — zero infra externa
- Filas: pagamentos ASAAS, disparos WhatsApp, retry

## Stack Versions (Recomendadas)

| Component | Version | Rationale |
|-----------|---------|-----------|
| Supabase CLI | latest | Local dev + migrations |
| @supabase/supabase-js | ^2.49 | Stable, typed |
| supabase (Python) | ^2.28.0 | Stable, async support |
| httpx | ^0.28 | ASAAS HTTP client |
| PostgreSQL | 15 | Supabase default |
| Docker | latest | Supabase local runtime |
| pgmq | ^1.4 | Queue in PostgreSQL |

## What NOT to Use
- `supabase-py` (PyPI name) — removed, use `supabase`
- Firebase Admin SDK — remove após migração
- Edge Functions — não necessárias para MVP
- `service_role` no frontend — risco de segurança
- `pg_graphql` — performance concerns

## Supabase Direct Migration Flow

| Phase | Scope | SDKs Active |
|-------|-------|------------|
| 1: Foundation | Supabase Auth & Schema Setup | Both (Dev) |
| 2: Core Features | CRUD Direct in Supabase | Both (Dev) |
| 3: Migration | WhatsApp Worker + One-shot Data Script | Both (Dev) |
| 4: Cleanup | Firebase SDK & Credentials Removal | Supabase only |

## Confidence Gaps
- `supabase` Python v3.0.0 stable date (medium confidence)
- ASAAS SDK production readiness (low confidence)
- Realtime RLS for channels (medium confidence)
