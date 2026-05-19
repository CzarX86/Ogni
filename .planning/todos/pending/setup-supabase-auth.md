---
title: Setup Supabase + Auth
date: 2026-05-18
priority: high
---

# Setup Supabase + Auth

## Objetivo
Criar projeto Supabase e configurar autenticação, substituindo Firebase Auth.

## Tarefas
- [ ] Criar projeto Supabase (definir organização, região, senha de DB)
- [ ] Configurar Supabase Auth (email/password como provider inicial)
- [ ] Configurar client Supabase no frontend (substituindo firebase.ts)
- [ ] Configurar admin client Supabase no backend Python (substituindo firebase.py)
- [ ] Migrar endpoints de auth (login, registro, reset de senha)
- [ ] Adaptar middleware de autenticação no backend FastAPI
- [ ] Implementar fluxo de mock auth para dev local (equivalente ao MOCK_AUTH=1 atual)
- [ ] Migrar tabela psychologists (primeira tabela, acoplada ao auth)

## Dependências
- [ ] Concluir inventário Firestore → PostgreSQL primeiro (modelagem da tabela psychologists)

## Referências
- `.planning/todos/pending/firestore-postgresql-inventory.md`
