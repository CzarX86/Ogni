# Roadmap — PsicoSecretary

## Fase 1: Fundação Supabase + Auth + Inventário
**Objetivo:** Setup do Supabase local, inventário de collections Firestore, modelagem PostgreSQL,
autenticação e dados base (psychologists + patients).
**Entregas:**
- Supabase CLI + Docker rodando localmente
- Inventário completo das collections Firestore com triagem de dead code
- Modelagem PostgreSQL de todas as collections (inclusive as que serão migradas depois)
- Schema com `psychologist_id` em todas as tabelas e RLS configurada
- Supabase Auth substituindo Firebase Auth (email/password)
- Endpoints de auth migrados (login, registro, reset de senha)
- Tabelas `psychologists` e `patients` criadas
- Mock auth para desenvolvimento local
**Status:** Pending
**Dependências:** Nenhuma
**Nota:** O inventário está incluso nesta fase como pré-requisito interno. Não é fase separada.
**Plans:** 5 plans

Plans:
- [ ] 01-01-PLAN.md — Infraestrutura Supabase local + Inventário Firestore + Migration inicial
- [ ] 01-02-PLAN.md — Schema PostgreSQL + RLS (todas tabelas de negócio) + Schema Push [BLOCKING]
- [ ] 01-03-PLAN.md — Backend: Migração Auth (Firebase -> Supabase) + SupabaseClient singleton
- [ ] 01-04-PLAN.md — Frontend: Substituição Firebase Auth -> Supabase Auth
- [x] 01-05-PLAN.md — Patient CRUD: Migração Firebase -> PostgreSQL via supabase-py

## Fase 2: MVP Core — Agenda, Presença e Cobrança
**Objetivo:** Psicóloga consegue cadastrar pacientes, gerenciar agenda, registrar presença e cobrar.
**Entregas:**
- CRUD de pacientes (1:n com psicóloga)
- Gerenciamento de agenda (visualização, slots, agendamento, cancelamento)
- Registro de presença em consultas
- Cálculo de valor a cobrar (pacotes mensais + consultas avulsas)
- Integração com gateway de pagamento ASAAS (boleto, cartão, Pix)
**Status:** Pending
**Dependências:** Fase 1

## Fase 3: Mensageria WhatsApp
**Objetivo:** Disparos automáticos de confirmação, lembretes e comunicação via WhatsApp (Evolution API).
**Entregas:**
- Confirmação automática de consulta via WhatsApp
- Lembretes de consulta
- Comunicação psicóloga-paciente
- Templates de mensagem aprovados
**Status:** Pending
**Dependências:** Fase 2

## Fase 4: Migração de Funcionalidades Existentes
**Objetivo:** Migrar o restante das funcionalidades clínicas e financeiras diretamente para o PostgreSQL (Supabase), completando a transição definitiva.
**Entregas:**
- Notas de evolução
- Supervisão clínica
- Financeiro completo (registros, despesas recorrentes, saldos)
- AI agents e assistente (conforme necessidade)
**Status:** Pending
**Dependências:** Fase 1

## Fase 5: Multi-tenant SaaS
**Objetivo:** Permitir múltiplas psicólogas/consultórios com isolamento de dados e faturamento.
**Entregas:**
- Onboarding multi-tenant
- Convites
- Faturamento por tenant
- Métricas e admin por tenant
**Status:** Future
**Dependências:** Fase 4
**Nota:** Schema já inclui `psychologist_id` desde a Fase 1. O trabalho aqui é
interface de onboarding, gestão de múltiplos tenants e faturamento da plataforma.
