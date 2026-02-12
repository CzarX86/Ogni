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

### 1.5 Supervisão entre Psicólogos (MVP 1.1)

- **TC-10**: Autoativação do supervisor: publicar perfil sem consentimento deve falhar; com consentimento deve permitir ativação.
- **TC-11**: Prefill IA de perfil: endpoint retorna sugestão editável e não publica automaticamente.
- **TC-12**: Catálogo: listar apenas perfis com `is_active=true` e `visibility_consent=true`.
- **TC-13**: Privacidade: criação de solicitação com e-mail/telefone/CPF deve ser bloqueada.
- **TC-14**: ACL do chat: usuário fora da solicitação não consegue ler/enviar mensagens.
- **TC-15**: Negociação: `free/flexible` confirmam; `blocked` só confirma após `unlock-blocked-slot`.
- **TC-16**: Conflito: confirmar horário com sobreposição em `appointments` deve falhar.
- **TC-17**: WhatsApp de sessão: confirmação gera envio imediato; em falha de envio deve criar fallback em `clinic_notifications`.
- **TC-18**: Lembretes: `d1` e `h1` saem do estado `pending` para `sent` após processamento (`worker` ou `POST /supervision/reminders/process-due`).

## 2. Critérios de Aceite do MVP

- [ ] PWA acessível via mobile sem erros de cache.
- [ ] Isolamento de dados entre Tenant A e Tenant B verificado (um não vê dados do outro).
- [ ] Logs estruturados presentes para todos os eventos de assinatura e financeiro.
- [ ] Tempo de resposta da IA (expansão de draft) médio < 10 segundos.
