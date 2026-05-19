# Roadmap — PsicoSecretary

## Fase 1: Fundação Supabase + Auth
**Objetivo:** Setup inicial do Supabase, migração de autenticação e modelo de dados base.
**Status:** Pending
**Dependências:** Nenhuma

## Fase 2: MVP Core — Agenda, Pacientes e Presença
**Objetivo:** Psicóloga consegue cadastrar pacientes, gerenciar agenda e registrar presença.
**Entregas:**
- CRUD de pacientes (1:n com psicóloga)
- Gerenciamento de agenda (visualização, agendamento, cancelamento)
- Registro de presença em consultas
- Cálculo de valor a cobrar (pacotes mensais + avulsas)
**Status:** Pending
**Dependências:** Fase 1

## Fase 3: Mensageria WhatsApp
**Objetivo:** Disparos automáticos de confirmação, lembretes e comunicação.
**Entregas:**
- Confirmação automática de consulta via WhatsApp
- Lembretes de consulta
- Comunicação psicóloga-paciente
**Status:** Pending
**Dependências:** Fase 2

## Fase 4: Migração de Funcionalidades Existentes
**Objetivo:** Migrar gradativamente o restante das funcionalidades do Firestore para PostgreSQL.
**Entregas:**
- Notas de evolução
- Supervisão clínica
- Financeiro completo
- AI agents e assistente
**Status:** Pending
**Dependências:** Fase 1

## Fase 5: Multi-tenant SaaS
**Objetivo:** Permitir múltiplas psicólogas/consultórios com isolamento de dados e faturamento.
**Entregas:**
- Onboarding multi-tenant
- Convites
- Faturamento por tenant
- Métricas e admin
**Status:** Future
**Dependências:** Fase 4
