---
title: Setup Supabase + Auth
date: 2026-05-18
priority: high
---

# Setup Supabase + Auth

## Objetivo
Configurar Supabase localmente via CLI + Docker e implementar autenticação, substituindo Firebase Auth.

## Tarefas

### Setup Supabase Local
- [ ] Instalar Supabase CLI (`brew install supabase/tap/supabase` no macOS)
- [ ] Rodar `supabase init` no diretório do projeto
- [ ] Rodar `supabase start` para subir PostgreSQL, Auth, Storage, Realtime em Docker local
- [ ] Verificar que todos os serviços locais estão rodando (Studio, API, DB)

### Auth
- [ ] Configurar Supabase Auth (email/password como provider inicial)
- [ ] Configurar client Supabase no frontend (`@supabase/supabase-js`, substituindo firebase.ts)
- [ ] Configurar admin client Supabase no backend Python (`supabase-py`, substituindo firebase.py)
- [ ] Migrar endpoints de auth: login, registro, reset de senha
- [ ] Adaptar middleware de autenticação no backend FastAPI (validar JWT do Supabase em vez de token Firebase)
- [ ] Implementar fluxo de mock auth para dev local (equivalente ao MOCK_AUTH=1 atual)

### Schema Base
- [ ] Criar tabela `psychologists` vinculada ao `auth.users` do Supabase
- [ ] Criar tabela `patients` com `psychologist_id` FK
- [ ] Configurar RLS policies: psychologist só acessa dados do próprio tenant

### Projeto Cloud (futuro)
- [ ] Criar projeto Supabase cloud (definir organização, região, plano)
- [ ] Migrar schema e dados do ambiente local para cloud
- [ ] Apontar frontend/backend para projeto cloud

## Dependências
- Inventário Firestore → PostgreSQL (modelagem das tabelas base) — incluso na Fase 1

## Referências
- `.planning/todos/pending/firestore-postgresql-inventory.md`
- `.planning/notes/supabase-migration-strategy.md`
- `.planning/ROADMAP.md`
- [Supabase Local Development](https://supabase.com/docs/guides/local-development)
- [Supabase Auth](https://supabase.com/docs/guides/auth)
