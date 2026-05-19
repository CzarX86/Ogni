---
title: Inventário Firestore → PostgreSQL
date: 2026-05-18
priority: high
---

# Inventário Firestore → PostgreSQL

## Objetivo
Mapear todas as collections do Firestore e modelar as tabelas equivalentes no PostgreSQL (Supabase).

## Passo 0: Triagem de Dead Code
Antes de mapear, classificar cada collection:

| Categoria | Critério | Ação |
|-----------|----------|------|
| **Migrar Agora** | Necessária para Fase 1-2 (MVP) | Mapear e criar migration |
| **Migrar Depois** | Usada em features pós-MVP | Mapear schema, migration futura |
| **Dead Code** | Não referenciada no código, legado, ou substituída | Não migrar |

Critério para identificar dead code: grepar no backend e frontend por referências à collection.
Se não houver nenhuma referência em código ativo → dead code.

## Collections Firestore Existentes

### Core (provavelmente Migrar Agora)
- [ ] psychologists
- [ ] patients
- [ ] appointments

### Provavelmente Migrar Depois
- [ ] invitations — multi-tenant, Fase 5
- [ ] evolution_notes — Fase 4
- [ ] patient_followups — Fase 4
- [ ] supervision — Fase 4

### Financeiras
- [ ] financial_records — Fase 4 (ou parcial na Fase 2)
- [ ] recurring_expenses — Fase 4
- [ ] patient_balances — Fase 2 (cobrança depende)

### AI/Tenant — Verificar dead code
- [ ] ai_usage_logs — verificar se é usado
- [ ] ai_status — verificar se é usado
- [ ] tenant_preferences — verificar se é usado
- [ ] tenant_configs — verificar se é usado
- [ ] ai_sessions — verificar se é usado
- [ ] ai_pre_reports — verificar se é usado
- [ ] ai_followup_batches — verificar se é usado
- [ ] ai_daily_pre_report_runs — verificar se é usado
- [ ] clinic_notifications — verificar se é usado
- [ ] ai_safety_events — verificar se é usado

## Tarefas
- [ ] Fazer triagem: grep em backend/app e frontend/src pra cada collection
- [ ] Classificar cada collection como Migrar Agora / Migrar Depois / Dead Code
- [ ] Para collections "Migrar Agora": mapear campos, tipos, índices, constraints
- [ ] Desenhar schema PostgreSQL com chaves estrangeiras, índices, RLS policies
- [ ] Incluir `psychologist_id` FK em todas as tabelas (multi-tenant desde dia 1)
- [ ] Criar primeira migration SQL para Supabase

## Referências
- `.planning/notes/supabase-migration-strategy.md`
- `firestore.rules` (contém hints sobre estrutura das collections)
- `backend/app/models/` (modelos Python do Firestore)
