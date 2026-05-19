---
title: Inventário Firestore → PostgreSQL
date: 2026-05-18
priority: high
---

# Inventário Firestore → PostgreSQL

## Objetivo
Mapear todas as collections do Firestore e modelar as tabelas equivalentes no PostgreSQL (Supabase).

## Collections Firestore Existentes (para mapear)

Core:
- psychologists
- patients
- appointments
- invitations

Clínicas:
- evolution_notes
- patient_followups
- supervision

Financeiras:
- financial_records
- recurring_expenses
- patient_balances

AI/Tenant:
- ai_usage_logs
- ai_status
- tenant_preferences
- tenant_configs
- ai_sessions
- ai_pre_reports
- ai_followup_batches
- ai_daily_pre_report_runs
- clinic_notifications
- ai_safety_events

## Tarefas
- [ ] Mapear schema de cada collection Firestore (campos, tipos, índices)
- [ ] Desenhar modelagem PostgreSQL com chaves estrangeiras, índices, constraints
- [ ] Decidir quais collections migrar agora (core) e quais depois
- [ ] Criar migration SQL inicial para Supabase

## Referências
- `.planning/notes/supabase-migration-strategy.md`
- `firestore.rules` (contém hints sobre estrutura das collections)
- `backend/app/models/` (modelos Python do Firestore)
