# Phase 3: Mensageria WhatsApp - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-05-28
**Phase:** 3-mensageria-whatsapp
**Areas discussed:** Modelo de disparo, Templates de mensagem, Chat psicologa-paciente, Dispatcher + Momento do lembrete

---

## Modelo de Disparo

| Option | Description | Selected |
|--------|-------------|----------|
| Totalmente automatico | Mensagens disparam via status transitions, sem intervencao manual | |
| Manual | Psicologa clica "Enviar" manualmente em cada consulta | |
| Automatico com toggle | Automatico por default, psicologa pode desabilitar por tipo ou paciente | ✓ |

**User's choice:** Automatico com toggle
**Notes:** Toggle em dois niveis (global + por paciente). Momento do disparo configuravel por tenant: agendamento, confirmacao, ou ambos.

### Toggle Granularity

| Option | Description | Selected |
|--------|-------------|----------|
| Toggle global | Um toggle na tela de Configuracoes para cada tipo | |
| Toggle por paciente | Toggle individual por paciente | |
| Ambos (global + paciente) | Global habilita, paciente decide individualmente | ✓ |

**User's choice:** Ambos — global + paciente

### Customizacao de Mensagens

| Option | Description | Selected |
|--------|-------------|----------|
| Editor de texto livre | Textarea com placeholders substituidos automaticamente | |
| WhatsApp Business Templates | Templates pre-aprovados pela Meta | |
| Ambos (texto livre + templates) | Editor de texto + suporte futuro a templates oficiais | ✓ |

**User's choice:** Ambos. Evolution API + Baileys inicialmente, preparado para WhatsApp Cloud API oficial.

---

## Templates de Mensagem

| Option | Description | Selected |
|--------|-------------|----------|
| 2 templates | Confirmacao + Lembrete. MVP enxuto. | |
| 5 templates | Confirmacao, Lembrete 24h, Lembrete 1h, Boas-vindas, Pagamento | ✓ |
| Ilimitado (por evento) | Psicologa cria quantos quiser | ✓ |

**User's choice:** 5 templates padrao + opcao de criar novos

### Variaveis (Placeholders)

| Option | Description | Selected |
|--------|-------------|----------|
| Essenciais (6) | {paciente}, {data}, {hora}, {psicologa}, {valor}, {forma_pagamento} | ✓ |
| Estendidas (10) | Essenciais + endereco, links, telefone | |
| Placeholders dinamicos | Qualquer campo como {campo} | |

**User's choice:** Essenciais — 6 variaveis

### Armazenamento dos Templates

| Option | Description | Selected |
|--------|-------------|----------|
| Banco de dados | Tabela message_templates no PostgreSQL, multi-tenant | ✓ |
| Hardcoded no codigo | Constantes, requer deploy | |
| Default + override | Default via config, override no banco | |

**User's choice:** Banco de dados (PostgreSQL)

---

## Chat Psicologa-Paciente

| Option | Description | Selected |
|--------|-------------|----------|
| Chat inline no app web | Interface de chat dentro do PsicoSecretary | ✓ |
| Redirecionar para WhatsApp | Botao wa.me/<numero> | |
| Ambos | Chat inline + opcao de abrir WhatsApp | |

**User's choice:** Chat inline no app web

### Historico de Mensagens

| Option | Description | Selected |
|--------|-------------|----------|
| PostgreSQL | Tabela chat_messages — enviadas + recebidas. Inbound via webhook Evolution API | ✓ |
| So mensagens enviadas | Sem webhook inbound | |
| Enviadas + recebidas | Historico completo bidirecional | ✓ |

**User's choice:** PostgreSQL com historico completo (enviadas + recebidas)

### Papel da IA no Chat

| Option | Description | Selected |
|--------|-------------|----------|
| IA secretaria ativa | IA responde automaticamente | ✓ (fim) |
| IA sugere, psicologa aprova | IA gera sugestao, psicologa decide enviar | ✓ (UAT) |
| Sem IA no chat MVP | Manual, IA fica para Fase 4 | |

**User's choice:** Fase UAT — IA sugere + psicologa aprova. Evoluir gradualmente para IA autonoma pos-validacao.

---

## Dispatcher + Momento do Lembrete

### Migracao do Dispatcher

| Option | Description | Selected |
|--------|-------------|----------|
| Migrar para PostgreSQL | Tabela whatsapp_outbox, supabase-py | ✓ |
| Migrar para PGMQ | Fila PGMQ (ja configurada para ASAAS) | |
| Manter Firestore | Divida tecnica controlada | |

**User's choice:** Migrar para PostgreSQL

### Momento do Lembrete

| Option | Description | Selected |
|--------|-------------|----------|
| 24h antes (unico) | Um lembrete, timing fixo | |
| Configuravel por psicologa | Horario definido nas configuracoes | ✓ |
| Multiplos lembretes | 24h + 1h antes, cada um com template proprio | ✓ |

**User's choice:** Multiplos lembretes, configuravel por psicologa

### Mecanismo de Scheduler

| Option | Description | Selected |
|--------|-------------|----------|
| APScheduler existente | CronTrigger a cada 15 min no main.py | ✓ |
| Cron job separado | Script standalone | |
| Agendamento dinamico | schedule_job no momento da criacao do appointment | |

**User's choice:** APScheduler existente

---

## Claude's Discretion

- Estrutura exata da UI do chat inline (componentes Vue, layout)
- Formato do editor de templates (textarea simples vs editor rico)
- Estrategia de polling para mensagens inbound (webhook vs polling)
- Indices e otimizacoes do whatsapp_outbox para retry queries

## Deferred Ideas

- IA secretaria totalmente autonoma — pos-validacao UAT
- Migracao para WhatsApp Cloud API oficial (Meta) — futuro
- Chat com suporte a midia (audio, imagem, documentos) — fora do MVP
- Patient self-booking via WhatsApp — Fase 5
- Chatbot com arvore de decisao para triagem — Fase 4
