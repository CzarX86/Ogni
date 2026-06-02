---
title: "Modular Cleanup v1 — Desabilitar Módulos Não-Core"
date: 2026-05-30
priority: high
depends_on: ".planning/notes/system-module-inventory.md"
---

Desabilitar módulos listados como 🔴 no inventário. Abordagem híbrida: comentar rotas + preservar código-fonte intacto.

## Objetivo

Reduzir superfície ativa do sistema para: agenda, pacientes, prontuário, financeiro (visão psicólogo), IA/chat, landing page, WhatsApp, configurações.

## Tarefas

### 1. Router — Comentar rotas dormentes
- Arquivo: `frontend/src/router/index.ts`
- Comentar lazy imports e definições de rota para todas as views 🔴 (29 views)
- Manter imports ativos para views 🟢 e 🟡
- Commitar com mensagem: `chore(cleanup): disable dormant frontend routes`

### 2. Navbar — Remover itens de menu dormentes
- Arquivo: `frontend/src/components/layout/Navbar.vue`
- Remover do `buildMenuItems()` os itens: assinatura, documentação, supervisão, curador, contador
- Simplificar menu `owner` para mostrar apenas: overview, pacientes, financeiro, configurações
- Commitar com mensagem: `chore(cleanup): remove dormant navbar menu items`

### 3. perspectiveAccess — Atualizar regras de acesso
- Arquivo: `frontend/src/config/perspectiveAccess.ts`
- Remover padrões de rota dormentes de cada perspectiva
- `owner`: manter apenas `/dashboard`, `/finance`, `/settings`
- `psychologist`: manter `/patients`, `/patients/:id`, `/records`, `/finance`, `/settings`, `/agenda`
- `patient` e `accountant`: esvaziar (features adiadas)
- Commitar com mensagem: `chore(cleanup): update perspective access rules to core scope`

### 4. Backend Router — Comentar routers dormentes
- Arquivo: `backend/app/main.py` (ou equivalente)
- Comentar `include_router` dos 11 módulos 🔴
- Comentar imports correspondentes
- Commitar com mensagem: `chore(cleanup): disable dormant backend API routers`

### 5. Backend Services — Comentar exports dormentes
- Arquivo: `backend/app/services/__init__.py`
- Comentar exports: `ClinicalAI`, `ClinicalAIUnavailableError`, `ClinicalAIResponseError`, `PreConsultationPipeline`, `agentos`, `AgentOSConfig`, `orb_branding`, `approval_manager`, `usage_tracker`, `supervision_privacy_guard`
- Commitar com mensagem: `chore(cleanup): disable dormant service exports`

### 6. Backend Agents — Comentar ClinicalAgent
- Arquivo: `backend/app/agents/__init__.py`
- Comentar import e export de `ClinicalAgent`
- Commitar com mensagem: `chore(cleanup): disable ClinicalAgent`

### 7. Verificação
- Rodar `npm run dev` no frontend — confirmar que menu está limpo, rotas core funcionam
- Rodar backend — confirmar que endpoints core respondem, dormentes retornam 404
- Navegar pelos fluxos core: agenda → paciente → prontuário → financeiro → chat IA

## Rollback

Cada commit é atômico e reversível. Para reativar um módulo: descomentar o trecho correspondente e reverter o commit específico.

## Notas

- Código-fonte permanece 100% intacto no disco — apenas comentado nos pontos de wiring (router, imports, exports)
- Componentes UI, models, e lógica de negócio não são alterados
- Ver `.planning/notes/system-module-inventory.md` para catálogo completo e status de cada módulo
