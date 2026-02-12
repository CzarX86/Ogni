# Fluxos de UX — RorschApp

## 1. Fluxo do Paciente (PWA)

### Agendamento e Gestão

```mermaid
graph TD
    A[Abrir PWA] --> B{Possui Contrato?}
    B -- Não --> C[Onboarding / Assinatura]
    B -- Sim --> D[Ver Lista de Consultas]
    D --> E[Confirmar D-1]
    D --> F[Solicitar Reagendamento]
    D --> G[Ver Meu Tratamento / Trackers]
```

### Financeiro e Férias

1.  **Financeiro**: Ver extrato -> Selecionar fatura -> Pagar (Pix/Link) -> Download NF (se disponível).
2.  **Férias**: Abrir Perfil -> Registrar Férias -> Selecionar Período -> Confirmar -> [Sistema cancela consultas e notifica terapeuta].

## 2. Fluxo do Terapeuta (Web)

### Gestão Clínica

1.  **Pré-consulta**: Agenda -> Selecionar Paciente -> Ver Relatório de IA (Resumo diário/evolução).
2.  **Pós-consulta**: Fim de sessão -> Gravar áudio ou nota rápida -> IA gera Draft -> Revisar/Editar -> Salvar no Prontuário.

### Gestão de Contratos e Preços

1.  **Mudança**: Perfil do Paciente -> Editar Preço/Modalidade -> Disparar Novo Contrato/Aditivo -> [Aguardar aceite do Paciente].

## 3. Fluxo do Contador

1.  **Relatórios**: Entrar no Portal -> Selecionar Clínica -> Período -> Baixar Relatório (Substitui Excel).
2.  **Upload**: Selecionar Paciente/Fatura -> Arrastar PDF da NF -> Disponibilizar (Notifica Paciente).

## 4. Fluxo de Supervisão (Psicólogo)

1. **Ativar perfil supervisor**: Supervisão -> Perfil -> Preencher formulário detalhado -> Confirmar consentimento -> Ativar no catálogo.
2. **Buscar supervisor**: Supervisão -> Encontrar Supervisores -> Filtrar por especialidade/abordagem -> Selecionar supervisor.
3. **Solicitar supervisão**: Preencher caso estruturado anonimizado -> Enviar solicitação.
4. **Negociar horário**: Chat da solicitação -> Propor horários (`free`/`flexible`) -> Supervisor pode liberar slot `blocked` pontualmente.
5. **Confirmar sessão**: Confirmar slot + link externo -> Sistema cria sessão e envia confirmação WhatsApp + link de calendário.
6. **Lembretes automáticos**: D-1 e H-1 por WhatsApp; se falhar, fallback para notificação interna.
