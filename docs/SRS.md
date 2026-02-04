# SRS — Especificação de Requisitos de Software

## 1. Requisitos Funcionais (RF)

### 1.1 Agenda, Confirmação e Reagendamento

**RF-AG-01 — Estados de disponibilidade**

- Manter estados: Livre, Ocupado, Bloqueado (não-trabalho), Flexibilização (exceções).
- “Flexibilização” deve permitir desbloqueio manual para encaixes.

**RF-AG-02 — Visual do paciente (lista, não calendário)**

- PWA do paciente mostra compromissos em lista com status (ex.: pendente/confirmado/reagendamento).

**RF-AG-03 — Confirmação automática (D-1)**

- Enviar pedido de confirmação um dia antes da consulta, sem horário fixo.
- Registrar status (confirmou / pediu ajuste / não respondeu).

**RF-AG-04 — Política de imprevistos/cancelamento parametrizável**

- Permitir configurar: janela de cancelamento sem penalidade (ex.: X horas antes), consequências por modalidade, regras de reposição.

**RF-AG-05 — Reagendamento/reposição guiada por disponibilidade**

- Oferecer slots válidos para escolha. Bloquear: horários bloqueados; conflito com consulta fixa; duas consultas no mesmo dia.

**RF-AG-06 — Janela de reposição**

- Intervalo conforme regra do terapeuta (padrão: mesma semana, avançando ~2–3 dias úteis na seguinte).

**RF-AG-07 — Registro de férias pelo paciente**

- PWA permite cadastrar período de férias. Notifica terapeuta e aplica regras.

**RF-AG-08 — Cancelamento automático por férias**

- Cancelar consultas no período com status “cancelada por férias”.

**RF-AG-09 — Liberação de agenda**

- Slots cancelados voltam a ficar disponíveis, respeitando bloqueios.

### 1.2 Financeiro

**RF-FI-01 — Modalidade avulso**: Cobrança apenas quando realizada.

**RF-FI-02 — Modalidade pacote**: Valor fixo mensal. Sessão perdida gera reposição.

**RF-FI-03 — Preço base + exceções**: Configurar preço base e permitir ajuste manual por paciente.

**RF-FI-04 — Desconto temporal**: Desconto com data início/fim e reversão automática.

**RF-FI-05 — Alerta de fim de desconto**: Notificar 1 mês antes do fim.

**RF-FI-06 — Ajuste por ausência do terapeuta**: Ajuste de cobrança ou reposição se terapeuta faltar.

**RF-FI-07 — Suspensão por férias do paciente**: Permitir suspensão temporária.

**RF-FI-08 — Portal financeiro do paciente**: Pagamentos (Pix/cartão), extrato e download de NFs.

**RF-FI-09 — Política de cobrança em férias**: Aplica regra financeira (suspensão ou crédito).

### 1.3 Contratos e Onboarding

**RF-CT-01 — Convite e onboarding**: Link via e-mail para criação de acesso e assinatura de contrato.

**RF-CT-02 — Aceite interativo**: Aceite por cláusula com evidência (check).

**RF-CT-03 — Assinatura eletrônica**: Click-to-sign, hash do PDF, timestamps e IP.

**RF-CT-04 — Bloqueio sem contrato**: Impede agendamento/uso até assinatura.

**RF-CT-05 — Versionamento**: Um contrato vigente por vez, histórico mantido.

**RF-CT-06 — Aditivos**: Disparo de novo contrato em caso de mudança de preço/modalidade.

**RF-CT-07 — Data de efetivação**: Regra de transição para novos contratos.

**RF-CT-08 — Integração Financeira**: Reflete mudanças de contrato na cobrança e extrato.

### 1.4 Fiscal

**RF-NF-01 — Relatório para contabilidade**: Substitui o Excel anual.

**RF-NF-02 — Portal do contador**: Acesso para upload de NFs e visualização de relatórios.

**RF-NF-03 — Disponibilização ao paciente**: Download direto no PWA.

### 1.5 Clínica + IA

**RF-IA-01 — Relatório pré-consulta**: Compila histórico, evolução, trackers e diário.

**RF-IA-02 — Pós-consulta (draft)**: Terapeuta grava áudio ou nota curta.

**RF-IA-03 — Processar draft**: IA expande para prontuário formal.

**RF-IA-04 — Trackers automáticos**: Contratos terapêuticos viram trackers no PWA do paciente.

**RF-IA-05 — Agentes especializados**: Customização por abordagem técnica.

### 1.6 Comunicação

**RF-CH-01 — Chat em dois níveis**: Suporte bot + escalonamento humano.

**RF-CH-02 — Detecção de risco**: Interrompe bot e prioriza escalonamento/ajuda em caso de crise.

---

## 2. Requisitos Não-Funcionais (RNF)

**RNF-01 — LGPD**: Criptografia em trânsito/repouso, auditoria total, minimização de dados.

**RNF-02 — Multi-tenant**: Isolamento estrito entre clínicas/terapeutas.

**RNF-03 — Confiabilidade**: Lembretes com retry e rastreabilidade. Backups testados.

**RNF-04 — Observabilidade**: Logs estruturados e métricas de falha/latência.

**RNF-05 — Segurança IA**: Guardrails de conteúdo, escopo explícito de não-substituição do terapeuta.
