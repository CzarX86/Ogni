# BRD — Plataforma SaaS de Gestão Terapêutica

## 1. Visão do Produto

Plataforma SaaS para psicólogos/terapeutas cobrindo Antes, Durante (futuro), Depois da consulta, com:

- **Admin do terapeuta**: agenda, regras, financeiro, prontuário/relatórios, IA.
- **App do paciente (PWA/atalho)**: agenda em lista, confirmação, tracking/diário, “meu tratamento”, financeiro, chat.
- **Portal do contador**: relatórios e upload de NFs.

## 2. Personagens (Atores)

- **Terapeuta**: Cliente principal. Foco em gestão clínica, financeira e suporte de IA.
- **Paciente**: Usuário do App. Foco em engajamento, acompanhamento (tracking) e facilidades financeiras/agenda.
- **Contador**: Usuário auxiliar. Foco em rotinas contábeis, relatórios e obrigações fiscais.

## 3. Ciclo de Vida da Consulta

A plataforma organiza as operações em três momentos críticos:

1. **Antes da Consulta**: Foco em preparação. Relatório pré-consulta, histórico, contratos (exercícios/combinados) e confirmação automática (24h).
2. **Durante a Consulta**: Foco em execução. Geração de insights em tempo real (fila de ideias para o futuro).
3. **Depois da Consulta**: Foco em digestão. Notas rápidas (áudio/texto), expansão via IA para rascunhos (drafts), atualização de trackers e evolução do paciente.

## 4. Ambientes do Sistema

- **Ambiente de Consultas**: Envolve todas as rotinas da terapia, relatórios e gestão de agenda.
- **Ambiente Financeiro**: Gestão de contas a pagar/receber, pacotes, avulsos e contabilidade.
- **Ambiente Legal**: Gestão de contratos ativos com pacientes e terceiros (advogados, contadores), armazenamento seguro de cláusulas e documentos.

## 5. Objetivos de Negócio

- Reduzir esforço operacional do terapeuta (confirmação, reposição, cobrança, notas e relatórios).
- Aumentar previsibilidade (políticas parametrizáveis; alertas de desconto; regras claras de reposição).
- Melhorar qualidade do atendimento (pré-consulta com contexto e insights; pós-consulta com “draft” estruturado).
- Entregar autoatendimento ao paciente (notas fiscais, pagamentos, tracking, comunicação).

## 3. Escopo por “Ambientes”

- **Consultas & Clínica**: agenda, confirmação, reagendamento/reposição, pré/pós-consulta, contratos terapêuticos e tracking.
- **Financeiro**: pacotes/avulso, pagamentos, suspensões/ajustes, extratos, relatórios.
- **Legal/Documentos**: repositório de contratos (pacientes e terceiros), evidências e documentos.
- **Fiscal (com contador)**: relatórios para contabilidade + upload e disponibilização de notas fiscais.

## 4. Premissas

- Lembrete/confirmação é 1 dia antes (≈24h), sem horário fixo.
- Agenda precisa de 4 categorias: livre, ocupado, bloqueado (não-trabalho), flexibilização (exceções).
- Pacote é valor fixo mensal com reposição; avulso cobra apenas se ocorreu.
- Reposição: preferencialmente mesma semana; pode ir para semana seguinte dentro de ~2–3 dias úteis, sem cair em dia bloqueado e sem duas consultas no mesmo dia para o paciente.
- Descontos devem ser temporários com alerta 1 mês antes de terminar.
- Paciente acessa via PWA/atalho, sem instalação complexa.
- Danilo/contador faz upload das NFs; paciente baixa no app.
- Dados são sensíveis ⇒ conformidade LGPD, criptografia, controle de acesso.

## 5. Itens “em Aberto” (Decisões de Produto)

1. Fluxo de aprovação do pós-consulta: IA pode escrever, mas o terapeuta aprova antes de “virar prontuário” (recomendação forte).
2. Formato dos trackers: checklist? escala? texto livre? combinação? (impacta UI + interpretação pela IA).
3. Durante a consulta (tempo real): fora do MVP; decidir se a arquitetura já deve “deixar gancho” (streaming) ou ignorar.
4. Conteúdo de guidelines para agentes: curadoria e formato permitidos (evitar passivo legal).
5. Quem recebe alertas: fim de desconto para terapeuta, paciente, ou ambos (configurável).
