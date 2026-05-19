---
title: Estratégia de Migração Firebase → Supabase
date: 2026-05-18
context: Sessão de exploração via /gsd-explore — decidido migrar Firebase/Firestore para Supabase como plataforma completa.
---

# Estratégia de Migração Firebase → Supabase

## Decisões

### Abordagem: Strangler Fig (Migração Progressiva)
- **Não** refazer o projeto do zero
- Substituir Firebase por Supabase uma funcionalidade de cada vez
- Fluxo: migra → testa → deleta código antigo
- Funcionalidades não-migradas continuam rodando no Firestore enquanto as migradas usam PostgreSQL

### Branch
- Criar branch `feat/supabase-migration` para isolar as alterações
- `main` preserva o estado atual do projeto

### Plataforma: Supabase Completa
- Supabase Auth (substitui Firebase Auth)
- Supabase PostgreSQL (substitui Firestore)
- Supabase Storage (se necessário)
- Supabase Realtime (se necessário)

## Frontend
- Mantido como está (Vue + Vite)
- Adaptar serviços para usar cliente Supabase em vez de Firebase SDK
- Melhorias incrementais ao longo do caminho

## MVP: 1 Psicóloga com Pacientes
- Primeira fase: single tenant (1 psicóloga, múltiplos pacientes)
- Futuro: multi-tenant SaaS com faturamento
- 4 funcionalidades core:
  1. Agenda (calendário, agendamento, confirmação WhatsApp)
  2. Presença (tracking para base de cobrança)
  3. Cobrança (pacotes mensais e consultas avulsas)
  4. Mensageria (disparos automáticos via WhatsApp)

## Ordem de Migração
1. Setup Supabase + Auth (trocar Firebase Auth)
2. Psicóloga + Pacientes (cadastro base, relação 1:n)
3. Agenda + Agendamento (slots, calendário)
4. Presença + Cobrança (registro de presença, pacotes)
5. WhatsApp (integração Evolution API)
