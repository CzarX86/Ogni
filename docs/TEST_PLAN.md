# Plano de Testes — RorschApp

## 1. Casos de Teste Críticos (MVP)

### 1.1 Agenda e Motor de Políticas

- **TC-01**: Tentar agendar reposição em dia bloqueado pelo terapeuta (Resultado: Deve falhar).
- **TC-02**: Verificar se confirmação D-1 é enviada corretamente para consulta agendada às 14h de amanhã.
- **TC-03**: Registrar férias do paciente e verificar se todas as consultas do período foram marcadas como "Cancelada (férias)".

### 1.2 Financeiro e Contratos

- **TC-04**: Fluxo de onboarding: Receber link, aceitar clauses, assinar e verificar se o status do paciente muda para `ativo`.
- **TC-05**: Mudança de preço: Terapeuta altera preço, paciente recebe notificação. Validar que o preço antigo é mantido até o aceite do novo contrato.
- **TC-06**: Alerta de desconto: Configurar desconto que vence em 30 dias e validar se o alerta foi disparado para o terapeuta.

### 1.3 Fiscal

- **TC-07**: Upload de NF pelo contador e download pelo paciente no PWA.

### 1.4 IA e Clínica

- **TC-08**: Geração de pré-consulta: Validar se dados do diário da última semana aparecem no resumo.
- **TC-09**: Expansão de draft: Gravar nota, gerar draft IA, editar manualmente e validar registro final no banco.

## 2. Critérios de Aceite do MVP

- [ ] PWA acessível via mobile sem erros de cache.
- [ ] Isolamento de dados entre Tenant A e Tenant B verificado (um não vê dados do outro).
- [ ] Logs estruturados presentes para todos os eventos de assinatura e financeiro.
- [ ] Tempo de resposta da IA (expansão de draft) médio < 10 segundos.
