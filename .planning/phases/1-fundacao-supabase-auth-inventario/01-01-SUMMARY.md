---
phase: 1-fundacao-supabase-auth-inventario
plan: 01
wave: 1
subsystem: infra+inventario
tags:
  - supabase
  - docker
  - firestore-inventory
  - migrations
  - seed-data
requires:
  - Docker running
  - Supabase CLI v2.100.0
provides:
  - supabase/config.toml
  - supabase/migrations/00001_initial_schema.sql
  - supabase/seed.sql
  - .planning/notes/firestore-inventory.md
  - backend/.env.example
  - frontend/.env.example
affects:
  - backend/ (env vars)
  - frontend/ (env vars)
tech-stack:
  added:
    - Supabase (local services via Docker)
    - pgcrypto (extension)
    - pgmq (extension)
  removed: []
  patterns:
    - supabase-py singleton (planned for 01-02)
    - Auth trigger handle_new_user (defined, not yet attached)
key-files:
  created:
    - supabase/config.toml
    - supabase/migrations/00001_initial_schema.sql
    - supabase/seed.sql
    - .planning/notes/firestore-inventory.md
    - backend/.env.example (modified)
    - frontend/.env.example (modified)
    - supabase/.gitignore
  modified: []
decisions:
  - "D-08: Inbucket -> Mailpit (Supabase CLI v2.100.0 usa Mailpit em vez de Inbucket para captura de emails; mesma porta 54324, mesma funcionalidade)"
metrics:
  duration: "16 min"
  completed: "2026-05-19T16:50-03:00"
  tasks: 3
  includes_checkpoint: false
scorecard:
  requirements:
    INF-01: "Supabase CLI + Docker rodando localmente"
    INF-02: "Inventario completo Firestore com triagem de dead code"
  artifacts:
    config_toml: "408 linhas, configurado com auth.email confirmations true"
    initial_migration: "43 linhas, pgcrypto+pgmq+handle_updated_at+handle_new_user"
    seed_sql: "21 linhas, 2 test users"
    firestore_inventory: "200 linhas, 22 collections classificadas"
    env_examples: "backend com SUPABASE_URL, frontend com VITE_SUPABASE_URL"
---

# Phase 1 Plan 01: Infraestrutura Supabase Local + Inventario Firestore

## Objective

Estabelecer o ambiente de desenvolvimento local com Supabase CLI + Docker, configurar as extensoes necessarias (pgcrypto, pgmq), criar mecanismos de trigger para auth, e realizar o inventario completo das collections Firestore com triagem de dead code.

## Results

### Task 1: Inicializar Supabase local + config.toml

- `supabase init` executado com sucesso
- `supabase/config.toml` configurado com: db major_version 15, auth.email enable_confirmations=true, analytics disabled
- `supabase start` bem-sucedido -- todos os servicos locais rodando
- Servicos: Studio (:54323), Mailpit (:54324), API (:54321), DB (:54322)
- `backend/.env.example` criado com SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_JWT_SECRET (placeholders)
- `frontend/.env.example` criado com VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY (placeholders)
- Variaveis Firebase existentes comentadas como `# [DEPRECATED - sera removido na Fase 4]`

### Task 2: Migration inicial (pgcrypto, pgmq, auth trigger, updated_at handler)

- `supabase/migrations/00001_initial_schema.sql` criado com:
  - `create extension if not exists pgcrypto` (gen_random_uuid - D-03)
  - `create extension if not exists pgmq` (async queues - INF-04)
  - `public.handle_updated_at()` trigger function (auto-update timestamps - D-05)
  - `public.handle_new_user()` trigger function (auto-create psychologist on signup)
- Nenhuma tabela de negocios incluida (deferido para plan 01-02)

### Task 3: Firestore inventory + seed.sql

- `.planning/notes/firestore-inventory.md` criado com:
  - Todas as 22 collections do `firestore.rules` classificadas
  - Contagem de referencias via `grep -rl` em `backend/app/` e `frontend/src/`
  - Tipos: identify (1), structured (6), clinical (2), config (4), system (9)
  - Status: migrate_phase1 (2), migrate_phase2 (5), migrate_phase4 (15), dead_code (0)
  - Tabela sumario com contagem por classificacao
- `supabase/seed.sql` criado com 2 usuarios de teste:
  - Maria Silva (maria.silva@example.com)
  - Ana Oliveira (ana.oliveira@example.com)
  - UUIDs fixos para previsibilidade

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking Issue] Porta 54322 ja alocada por projeto Supabase anterior**
- **Found during:** Task 1 (supabase start)
- **Issue:** Outro projeto Supabase ("metodoreal") estava rodando e ocupando a porta 54322 do banco de dados
- **Fix:** Executado `supabase stop --project-id metodoreal` para liberar as portas
- **Commit:** df058455 (parte do setup geral)

**2. [Rule 3 - Documentation] Supabase CLI v2.100.0 usa Mailpit em vez de Inbucket**
- **Found during:** Task 1 (supabase start output)
- **Issue:** O plano referencia "Inbucket" para captura de emails, mas a versao atual do Supabase CLI usa "Mailpit" -- ambos cumprem a mesma funcao na mesma porta (54324)
- **Action:** Nenhuma correcao necessaria -- atualizado apenas este SUMMARY com a nota D-08
- **Commit:** N/A (documentacao)

## Known Stubs

Nenhum. Todos os arquivos criados contem dados funcionais ou placeholders intencionais (.env.example).

## Threat Flags

Nenhum. Nenhuma superficie de seguranca alem do modelo de ameacas do plano.

## Artefatos e Metricas

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | Inicializar Supabase local + config.toml | df058455 | supabase/config.toml, backend/.env.example, frontend/.env.example |
| 1b | Supabase .gitignore | 01c3ddc3 | supabase/.gitignore |
| 2 | Migration inicial | c3564ac4 | supabase/migrations/00001_initial_schema.sql |
| 3 | Firestore inventory + seed.sql | d806f398 | .planning/notes/firestore-inventory.md, supabase/seed.sql |

## Key Decisions

- **D-08 revalidated:** Mailpit substitui Inbucket na versao atual do Supabase CLI. Mesma funcao (captura de email local), mesma porta (54324).
- **D-09 confirmed:** Docker stacks separados. Supabase CLI gerencia o proprio docker-compose sem conflito com `docker/evolution/docker-compose.yml`.

## Links Funcionais

- `supabase/config.toml` -> `docker-compose` (gerenciado pelo `supabase start`)
- `backend/.env.example` -> `backend/app/services/supabase.py` (via SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
- `frontend/.env.example` -> `frontend/src/services/supabase.ts` (via VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY)
