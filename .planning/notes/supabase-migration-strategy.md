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
- Durante desenvolvimento, frontend pode acessar Firestore (features antigas) e Supabase (features novas)
  simultaneamente — é esperado e temporário. Ao final da migração, Firestore SDK é removido.

### Branch
- Branch `feat/supabase-migration` para isolar as alterações
- `main` preserva o estado atual do projeto

### Plataforma: Supabase Completa
- Supabase Auth (substitui Firebase Auth)
- Supabase PostgreSQL (substitui Firestore)
- Supabase Storage — postergado. Avaliar quando funcionalidades de upload/armazenamento forem migradas.
- Supabase Realtime — postergado. Avaliar quando funcionalidades de notificação em tempo real forem implementadas.
- Desenvolvimento local: Supabase CLI + Docker (`supabase init` + `supabase start`)
- Projeto cloud Supabase criado apenas quando MVP estiver funcional localmente

### Migração de Usuários
- Sistema ainda não está em produção — zero usuários para migrar
- Firebase Auth será substituído sem necessidade de token migration ou forced reset

### Gateway de Pagamento
- ASAAS (asaas.com) — gateway de cobrança via boleto, cartão de crédito e Pix
- Integração será feita na Fase 2, componente de Cobrança

## Frontend
- Mantido como está (Vue + Vite)
- Adaptar serviços para usar cliente Supabase em vez de Firebase SDK
- Melhorias incrementais ao longo do caminho

## Esquema Multi-tenant desde o Dia 1
- Todas as tabelas incluem `psychologist_id` como chave estrangeira
- Apesar de começar com 1 psicóloga, o schema é projetado para isolamento por tenant
- Row-Level Security (RLS) configurada com `psychologist_id = auth.uid()` desde a primeira migration
- Evita retrabalho de schema quando o sistema evoluir para SaaS multi-tenant
- Collections Firestore já seguem esse padrão (`resource.data.psychologist_id == request.auth.uid`)

## MVP: 1 Psicóloga com Pacientes
- Primeira fase: single tenant operacional (1 psicóloga, múltiplos pacientes)
- Futuro: multi-tenant SaaS com faturamento
- MVP inclui (Fase 1 + Fase 2 do roadmap):
  1. **Setup Supabase + Auth** — projeto local, autenticação, modelo base
  2. **Agenda** — calendário, agendamento por paciente
  3. **Presença** — tracking de comparecimento para base de cobrança
  4. **Cobrança** — pacotes mensais e consultas avulsas, gateway ASAAS
- Pós-MVP (Fase 3+):
  5. **WhatsApp** — confirmação e mensageria automática (depende de agenda + paciente funcionando)

## Ordem de Migração
1. **Fase 1:** Setup Supabase + Auth (substituir Firebase Auth)
2. **Fase 1:** Inventário + Modelagem PostgreSQL de todas as collections
3. **Fase 1:** Psicóloga + Pacientes (cadastro base, relação 1:n)
4. **Fase 2:** Agenda + Agendamento (slots, calendário)
5. **Fase 2:** Presença + Cobrança (registro de presença, pacotes, ASAAS)
6. **Fase 3:** WhatsApp (confirmação e mensageria via Evolution API)
7. **Fase 4:** Funcionalidades restantes (evolução clínica, financeiro, AI agents)
