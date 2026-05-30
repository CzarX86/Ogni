---
title: "Dashboard Reactivation Playbook"
trigger_condition: "Métricas do core estabilizadas (agenda, pacientes, prontuário, financeiro funcionando em produção sem incidentes por 2 semanas) E usuários pedindo dashboards/insights"
planted_date: 2026-05-30
---

Ordem sugerida de reativação dos dashboards, baseada em valor de negócio e menor acoplamento.

## Critérios para Reativar

- Core estável em produção (2+ semanas sem incidentes críticos)
- Feedback de usuários indicando necessidade
- Tempo disponível para testar cada reativação isoladamente

## Ordem de Reativação

### Fase 1: Dashboards Operacionais (baixo risco, alto valor)

1. **Dashboard.vue** — Dashboard pós-login do psicólogo
   - Dependências: `usePerspective`, `useAuth` (já ativos)
   - Risco: baixo. É view isolada, sem backend dedicado.
   - Descomentar: router import + route definition

2. **PsychologistDashboard.vue** — Dashboard enriquecido do psicólogo
   - Dependências: `useFinance`, `useAppointments` (já ativos)
   - Risco: baixo. Dados vêm de composables core ativos.

### Fase 2: Dashboards Admin Leves (médio risco)

3. **AdminDashboard.vue + AdminOverview.vue** — Métricas SaaS
   - Dependências: `AdminOverview.vue`, `admin/overview` router
   - Risco: médio. Requer reativar 1 backend router + 1 view.

4. **AdminAccountants.vue** — Gestão de contadores
   - Dependências: `admin/accountants` router, `accountants_public.py`
   - Risco: médio. Backend isolado.

### Fase 3: Dashboards Admin Complexos (médio-alto risco)

5. **AdminIntegrations.vue** — Integrações (ASAAS, WhatsApp)
   - Dependências: `integrations/` components, múltiplos serviços
   - Risco: médio. Toca WhatsApp e ASAAS que estão ativos.

6. **AdminOperations.vue** — Logs e jobs
   - Dependências: `admin.py`, scheduler
   - Risco: médio. Precisa testar jobs periódicos.

### Fase 4: Features Avançadas (alto risco, reativar com cautela)

7. **AdminAIInsights.vue + AdminAIToolLogs.vue + AdminAgentOps.vue** — IA insights
   - Dependências: `ai.py`, `clinical_ai.py`, `usage.py`, `agentos.py`, `admin/ai_tool_calls`
   - Risco: alto. Muitos serviços interligados.

8. **AdminBillingMatrix.vue + AdminApprovalTasks.vue** — Financeiro avançado
   - Dependências: `admin/billing`, `admin/approvals`, `approval_manager`
   - Risco: alto. Impacta fluxo financeiro.

### Fase 5: Features Experimentais (reativar sob demanda)

9. **SupervisionHub.vue** — Supervisão clínica
10. **Subscription.vue** — Gestão de assinatura
11. **AccountantDashboard.vue** — Dashboard do contador
12. **CuratorDashboard.vue** — Curadoria
13. **PatientAgenda.vue + PatientContracts.vue + PatientPayments.vue** — Visão paciente

## ⚫ Nunca Reativar (Teste/Debug)

- `OrbTest.vue` — Manter comentado. Usado apenas em dev.
- `NeumorphicBento.vue` — Experimento visual. Descarte futuro.
- `AdminDesignSystem.vue` — Internal dev tool. Manter comentado.

## Processo de Reativação

Para cada item:
1. Descomentar router import + route definition
2. Descomentar backend router (se houver)
3. Descomentar service exports necessários
4. Rodar smoke test dos fluxos core (garantir que nada quebrou)
5. Testar feature reativada isoladamente
6. Commitar com mensagem: `feat(reactivation): re-enable {feature}`
