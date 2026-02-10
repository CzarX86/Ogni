# SRS — Especificação de Requisitos de Software

## 1. Requisitos Funcionais (RF)

### 1.1 Agenda, Confirmação e Políticas (Motor de Regras)

**RF-AG-04 — Motor de Políticas baseada em Templates**

- Todas as lógicas de negócio (cancelamento, reposição, cobrança) devem ser configuradas como templates.
- **Customização**: Permitir ativação/desativação, edição e criação de novas políticas por psicólogo (modelo Multi-tenant/SaaS).
- **IA-Assisted Rules**: Integrar IA para brainstorming, validação e transformação de ideias de regras em objetos/classes consistentes no banco de dados.

**RF-AG-03 — Confirmação Automática e Imprevistos**

- Enviar pedido de confirmação 24h antes da consulta via Bot.
- **Política de Imprevistos**: Permitir desmarcação até X horas antes (ex: 5h para avulso, 3h para pacote) via app, com lógica de cobrança automática se o prazo for perdido.

### 1.5 Clínica + IA (Especialização e Ciclo)

**RF-IA-01 — Relatório Pré-Consulta (PDF)**

- Geração automática de relatório com histórico, contratos ativos, evolução e **Sugestão de Abordagem** baseada na técnica do terapeuta.
- Opção de exportação para PDF para impressão.

**RF-IA-02 — Agentes Especializados (Robôs)**

- Criação de agentes especializados em diferentes técnicas (TCC, Junguiana, etc.).
- **Material de Guideline**: Alimentar robôs com arquivos Markdown contendo livros, orientações e técnicas acessórias (ex: Terapia do Esquema).

**RF-IA-03 — Pós-Consulta e Brainstorming**

- Registro rápido de áudios ou notas escritas logo após a consulta (Draft).
- **IA-Brainstorming**: IA auxilia o terapeuta a expandir notas, mantendo contexto da teoria, histórico e última sessão.
- **Digestão de Dados**: Após conclusão, a IA preenche automaticamente históricos de evolução e contratos terapêuticos.

### 1.6 App do Paciente (PWA)

**RF-PA-01 — Financeiro e Pagamentos**

- Disponibilizar link/boleto para Pix e integração com Cartão de Crédito.
- Extrato financeiro (faturas pagas, atrasadas, a vencer - estimadas).
- **IR**: Download de notas fiscais individuais ou relatório consolidado para Imposto de Renda.

**RF-PA-02 — Diário e Tracking Dinâmico**

- Registro de hábitos, notas de diário e eventos (ex: brigas, sentimentos).
- **Tracker Integration**: Contratos feitos em consulta (ex: "beber água", "acordar cedo") transformam-se em trackers dinâmicos no app do paciente.
- Compartilhamento seletivo de notas com o terapeuta.

**RF-PA-03 — Chat e Triagem de Crise**

- Chat direto com terapeuta + Bot de suporte emocional.
- **Triagem de Emergência**: Bot deve seguir orientações de abordagem em crises.
- **Protocolo de Risco**: Identificação de ideação suicida e recomendação imediata/obrigatória de serviços de emergência (ex: CVV).

---

## 2. Requisitos Não-Funcionais (RNF)

**RNF-01 — LGPD**: Criptografia em trânsito/repouso, auditoria total, minimização de dados.

**RNF-02 — Multi-tenant**: Isolamento estrito entre clínicas/terapeutas.

**RNF-03 — Confiabilidade**: Lembretes com retry e rastreabilidade. Backups testados.

**RNF-04 — Observabilidade**: Logs estruturados e métricas de falha/latência.

**RNF-05 — Segurança IA**: Guardrails de conteúdo, escopo explícito de não-substituição do terapeuta.
