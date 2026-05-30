---
title: "System Module Inventory — Cleanup Baseline"
date: 2026-05-30
context: Preparação para desabilitar módulos não-core. Mantém ativos: agenda, pacientes, prontuário, financeiro (visão psicólogo), IA/chat, landing page, WhatsApp, configurações.
---

## Status Legend

| Símbolo | Significado |
|---------|-------------|
| 🟢 | Ativo — core, será mantido |
| 🟡 | Ativo mas requer revisão/refatoração |
| 🔴 | Dormente — será desabilitado |
| ⚫ | Não funcional / placeholder / teste |

---

## 1. Frontend Views

### 🟢 Views Ativas (Core)

| View | Rota | Propósito |
|------|------|-----------|
| `Agenda.vue` | `/agenda` | Agenda/calendário do psicólogo |
| `Patients.vue` | `/patients` | Lista de pacientes |
| `PatientDetails.vue` | `/patients/:id` | Detalhes do paciente |
| `Records.vue` | `/records` | Prontuário eletrônico |
| `Finance.vue` | `/finance` | Controle financeiro do psicólogo |
| `LandingPage.vue` | `/` | Landing page pública |
| `Login.vue` | `/login` | Autenticação |

### 🟡 Views Ativas (Revisão Necessária)

| View | Rota | Propósito | Nota |
|------|------|-----------|------|
| `Settings.vue` | `/settings` | Configurações do usuário | UI quebrada, precisa refatoração |

### 🔴 Views Dormentes — Admin Dashboards

| View | Rota | Propósito | Dependências |
|------|------|-----------|-------------|
| `Dashboard.vue` | `/dashboard` | Dashboard genérico pós-login | `usePerspective`, `useAuth` |
| `AdminDashboard.vue` | `/admin/overview` via redirect | Dashboard admin principal | `AdminOverview.vue` |
| `AdminOverview.vue` | `/admin/overview` | Métricas SaaS | `AdminDashboard.vue` |
| `AdminOperations.vue` | `/admin/operations` | Operações (logs, jobs) | Backend `admin.py` |
| `AdminIntegrations.vue` | `/admin/integrations` | Integrações (ASAAS, WhatsApp) | `integrations/` components |
| `AdminAccountants.vue` | `/admin/accounting` | Gestão de contadores | Backend `admin/accountants` |
| `AdminOnboardingAnalytics.vue` | `/admin/onboarding` | Analytics de onboarding | Backend `admin/onboarding` |
| `AdminAIInsights.vue` | `/admin/ai` | Insights de IA | `ai.py`, agent ops |
| `AdminBillingMatrix.vue` | `/admin/billing-matrix` | Matriz de cobrança | Backend `admin/billing` |
| `AdminApprovalTasks.vue` | `/admin/approvals` | Tarefas de aprovação | `approval_manager` service |
| `AdminAIToolLogs.vue` | `/admin/ai-logs` | Logs de tool calls da IA | `admin/ai_tool_calls` |
| `AdminAgentOps.vue` | `/admin/agent-ops` | Operações de agentes | `agent_manager`, `agentos` |
| `AdminOrbStudio.vue` | `/admin/orb` | Estúdio de branding do Orb | `orb_branding` service |
| `AdminDesignSystem.vue` | N/A (dev only) | Design system interno | UI components |

### 🔴 Views Dormentes — Dashboards Específicos

| View | Rota | Propósito | Dependências |
|------|------|-----------|-------------|
| `PsychologistDashboard.vue` | (não roteado) | Dashboard do psicólogo | — |
| `CuratorDashboard.vue` | `/curator` | Dashboard do curador | — |
| `AccountantDashboard.vue` | `/accountant` | Dashboard do contador | `accountants_public.py` |

### 🔴 Views Dormentes — Fluxos de Paciente

| View | Rota | Propósito | Dependências |
|------|------|-----------|-------------|
| `PatientAgenda.vue` | `/patient/agenda` | Agenda vista pelo paciente | `appointments.py` |
| `PatientContracts.vue` | `/patient/contracts` | Contratos do paciente | `billing.py` |
| `PatientPayments.vue` | (não roteado) | Pagamentos do paciente | `finance.py` |
| `PatientStatement.vue` | `/financeiro/extrato/:id` | Extrato financeiro | `finance.py` |
| `PatientInvitation.vue` | `/register/:token` | Convite de paciente | `invitations.py` |
| `PatientOnboarding.vue` | (não roteado) | Onboarding do paciente | — |
| `UsageStatement.vue` | `/ai/extrato` | Extrato de uso de IA | `usage.py`, `usage_tracker` |

### 🔴 Views Dormentes — Outros

| View | Rota | Propósito | Dependências |
|------|------|-----------|-------------|
| `Subscription.vue` | `/subscription` | Gestão de assinatura | `billing_catalog`, plano |
| `Docs.vue` | `/docs`, `/docs/:id` | Documentação interna | — |
| `Onboarding.vue` | `/onboarding` | Wizard de setup inicial | `psychologists.py` |
| `SupervisionHub.vue` | `/supervision` | Hub de supervisão | `supervision.py`, `clinical_ai.py` |
| `AccountantAffiliateLanding.vue` | (não roteado) | Landing de afiliado contador | — |

### ⚫ Views de Teste/Dev

| View | Rota | Propósito |
|------|------|-----------|
| `OrbTest.vue` | (não roteado) | Teste do componente Orb |
| `NeumorphicBento.vue` | (não roteado) | Experimento visual |

---

## 2. Frontend Components

### 🟢 Componentes Ativos

| Diretório | Propósito | Status |
|-----------|-----------|--------|
| `components/agenda/` | Componentes da agenda | 🟢 Core |
| `components/patient/` | Componentes de paciente | 🟢 Core |
| `components/finance/` | Componentes financeiros | 🟢 Core |
| `components/assistant/` | Orb + chat IA | 🟢 Core |
| `components/layout/` | Navbar, sidebar, shell | 🟢 Core |
| `components/auth/` | Formulários de auth | 🟢 Core |
| `components/ui/` | Design system base | 🟢 Core |

### 🔴 Componentes Dormentes

| Diretório | Propósito |
|-----------|-----------|
| `components/settings/` | Configurações — ativo mas refatorar |
| `components/integrations/` | Integrações admin — dormente |
| `components/onboarding/` | Onboarding wizard — dormente |
| `components/supervision/` | Supervisão — dormente |

---

## 3. Frontend Composables

| Composable | Propósito | Status |
|------------|-----------|--------|
| `useAuth.ts` | Autenticação | 🟢 |
| `useAppointments.ts` | Agenda | 🟢 |
| `useFinance.ts` | Financeiro | 🟢 |
| `useRecords.ts` | Prontuário | 🟢 |
| `useChat.ts` | Chat IA | 🟢 |
| `useAssistant.ts` | Orb assistente | 🟢 |
| `useAssistantSheet.ts` | Sheet do assistente | 🟢 |
| `useAIDispatcher.ts` | Dispatcher IA | 🟢 |
| `useAIAssistantTasks.ts` | Tasks do assistente | 🟢 |
| `usePerspective.ts` | Perspectiva/role | 🟢 |
| `useFeatureAccess.ts` | Feature flags | 🟢 |
| `useUIPreferences.ts` | Preferências de UI | 🟢 |
| `useFavicon.ts` | Favicon dinâmico | 🟡 manter |
| `useDOMScout.ts` | Scout de DOM | 🔴 |
| `useMagneticTooltip.ts` | Tooltip magnético | 🔴 |
| `useOrbBranding.ts` | Branding do Orb | 🔴 |
| `useTemplates.ts` | Templates de mensagem | 🔴 (WhatsApp templates — manter ref) |
| `useWhatsAppSettings.ts` | Config WhatsApp | 🟡 (WhatsApp ativo) |
| `useAudioReactive.ts` | Áudio reativo | 🔴 |

---

## 4. Frontend Services

| Service | Propósito | Status |
|---------|-----------|--------|
| `api.ts` | HTTP client | 🟢 |
| `supabase.ts` | Supabase client | 🟢 |
| `clientStorage.ts` | Storage local | 🟢 |

---

## 5. Backend API Modules

### 🟢 Ativos (Core)

| Módulo | Propósito |
|--------|-----------|
| `appointments.py` | Endpoints de agendamento |
| `patients.py` | CRUD de pacientes |
| `patient.py` | Endpoints de paciente individual |
| `finance.py` + `finance/` | Controle financeiro |
| `billing.py` | Cobrança recorrente |
| `chat.py` + `chat/` | Chat e assistente IA |
| `auth_public.py` | Auth pública (login, refresh) |
| `psychologists.py` | Dados do psicólogo (perfil, permissões) |

### 🟡 Ativos (Manter mas com Ressalvas)

| Módulo | Propósito | Ressalva |
|--------|-----------|----------|
| `whatsapp.py` | WhatsApp via Evolution API | Ativo, depende de webhook |
| `webhooks.py` | Webhooks gerais | Revisar quais ativos |
| `asaas_webhooks.py` | Webhooks ASAAS | Essencial para financeiro |
| `settings endpoints` (em `admin.py` ou dispersos) | Configurações | Refatorar junto com Settings.vue |

### 🔴 Dormentes

| Módulo | Propósito | Dependências |
|--------|-----------|-------------|
| `admin.py` | Rota admin monolítica | — |
| `admin/` (13 sub-routers) | CRUDs administrativos | `admin/*` services |
| `ai.py` | AI insights genéricos | `ai.py` model |
| `clinical_ai.py` | IA clínica | `clinical.py` model |
| `supervision.py` | Supervisão clínica | `supervision.py` model |
| `invitations.py` | Convites de paciente | — |
| `feedback.py` | Feedback do usuário | — |
| `usage.py` | Extrato de uso | `usage_tracker` service |
| `attendance.py` | Registro de presença | — |
| `accountants_public.py` | Rotas públicas do contador | — |

---

## 6. Backend Services

### 🟢 Ativos (Core)

| Service | Propósito |
|---------|-----------|
| `auth.py` | `get_current_user`, `is_owner`, `is_accountant` |
| `whatsapp_service.py` | Integração WhatsApp |
| `whatsapp_dispatcher.py` | Dispatcher de mensagens |
| `email_service.py` | Envio de emails |
| `webpush_service.py` | Push notifications |
| `billing_catalog.py` | Catálogo de planos |
| `feature_access.py` | Feature flags |
| `rate_limiter.py` | Rate limiting |
| `health_check.py` | Health check |
| `avatar_resolver.py` | Resolução de avatares |
| `calendar_links.py` | Links Google Calendar |

### 🟡 Ativos (IA Core — Manter)

| Service | Propósito |
|---------|-----------|
| `agent_manager.py` | Orquestrador de agentes |
| `agent_action_executor.py` | Executor de ações |
| `prompt_registry.py` | Registro de prompts |
| `ai_execution.py` | Execução com deadline |
| `ai_model_factory.py` | Factory de modelos |
| `model_router.py` | Roteamento de modelos |
| `evolution_ai.py` | Evolution AI |
| `pre_consultation_pipeline.py` | Pipeline pré-consulta |
| `bio_generator.py` | Gerador de bio |
| `context_cache.py` | Cache de contexto |
| `parallel_tool_executor.py` | Executor paralelo |
| `embedding_service.py` | Geração de embeddings |

### 🔴 Dormentes

| Service | Propósito | Motivo |
|---------|-----------|--------|
| `clinical_ai.py` | IA clínica | Feature não-core |
| `agentos.py` | AgentOS config | Admin/internal |
| `usage_tracker.py` | Tracker de uso | Dashboard admin |
| `approval_manager.py` | Aprovações | Dashboard admin |
| `orb_branding.py` | Branding do Orb | Admin feature |
| `supervision_privacy_guard.py` | Privacidade supervisão | Supervisão dormente |

---

## 7. Backend Models

| Model | Status | Nota |
|-------|--------|------|
| `base.py` | 🟢 | Modelo base |
| `patient.py` | 🟢 | Core |
| `psychologist.py` | 🟢 | Core |
| `appointments.py` | 🟢 | Core |
| `finance.py` | 🟢 | Core |
| `schemas.py` | 🟢 | Schemas compartilhados |
| `ai.py` | 🔴 | Admin AI insights |
| `clinical.py` | 🔴 | Supervisão clínica |
| `supervision.py` | 🔴 | Supervisão |

---

## 8. Backend Agents

| Agent | Status | Nota |
|-------|--------|------|
| `RorschSecretary` | 🟢 | Agente principal — ativo |
| `SecretaryOrchestrator` | 🟢 | Orquestrador — ativo |
| `SchedulingAgent` | 🟢 | Agenda — core |
| `PatientCareAgent` | 🟢 | Paciente — core |
| `FinanceAgent` | 🟢 | Financeiro — core |
| `ClinicalAgent` | 🔴 | Clínico — dormir |

---

## 9. Config de Perspectiva/Rotas (perspectiveAccess.ts)

Regras atuais de acesso por role. Precisam ser atualizadas para refletir novo escopo:

| Perspectiva | Rotas atuais | Ação |
|-------------|-------------|------|
| `owner` | 17 rotas (admin/*, finance, settings, supervision, etc.) | Reduzir para core + admin mínimo |
| `psychologist` | 11 rotas (dashboard, patients, finance, records, settings, supervision, subscription, etc.) | Remover: supervision, subscription, dashboard, ai/extrato |
| `patient` | 5 rotas | Todas dormentes (visão paciente adiada) |
| `accountant` | 3 rotas | Todas dormentes |

---

## 10. Resumo de Dependências Críticas

Antes de desabilitar um módulo, verificar:

1. **Navbar (Navbar.vue)** — Menu items são gerados por `perspective`. Remover itens do menu builder.
2. **Router (index.ts)** — Lazy imports. Comentar rotas + imports.
3. **perspectiveAccess.ts** — Remover padrões de rota das listas de permissão.
4. **Backend main.py** — Comentar `include_router` dos módulos dormentes.
5. **Backend `__init__.py`** — Comentar exports de serviços/modules dormentes.
6. **Agents `__init__.py`** — Comentar `ClinicalAgent`.

---

## 11. Contagem Final

| Categoria | 🟢 Ativo | 🟡 Ativo c/ ressalva | 🔴 Dormente | ⚫ Teste |
|-----------|---------|---------------------|-------------|---------|
| Views | 7 | 1 | 29 | 2 |
| Componentes (dirs) | 7 | 1 | 4 | 0 |
| Composables | 11 | 2 | 6 | 0 |
| API modules | 7 | 3 | 11 | 0 |
| Services | 12 | 11 | 6 | 0 |
| Models | 6 | 0 | 3 | 0 |
| Agents | 3 | 0 | 1 | 0 |
| **Total** | **53** | **18** | **61** | **2** |
