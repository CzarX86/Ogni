# Secretária Virtual Inteligente (Agno)

A **Secretária IA** é o diferencial tecnológico do RorschApp. Alimentada pelo framework **Agno**, ela não é apenas um chatbot, mas um agente inteligente capaz de interagir com as ferramentas da sua clínica para automatizar seu fluxo de trabalho.

## Capacidades Avançadas

A nossa IA possui três camadas de inteligência integradas:

### 1. Consciência Temporal

Ela entende o fluxo do tempo. Se você perguntar _"quem atendo amanhã às 14h?"_, ela calcula a data correta baseada no momento atual e consulta a agenda em milissegundos.

### 2. Memória Persistente

Utilizando **Firestore**, a Secretária se lembra de conversas anteriores. Ela retém o contexto para que você não precise repetir informações, tornando a interação natural e eficiente.

### 3. Integração com o Ecossistema (Tools)

Ela possui "mãos" para agir dentro do sistema:

- **Ferramentas de Agenda**: Consulta e reserva horários.
- **Ferramentas de Pacientes**: Busca detalhes, registros e históricos.
- **Ferramentas de Finanças**: Gera resumos de faturamento e lucro.
- **Ponte de UI (Bridge)**: Sugere preenchimento de formulários diretamente na tela.

---

## Exemplos de Interação Profissional

| Objetivo           | O que dizer à IA                                                            |
| :----------------- | :-------------------------------------------------------------------------- |
| **Agendamento**    | "Pode marcar a Luísa para quarta que vem no primeiro horário vago?"         |
| **Resumo Clínico** | "Me dê um resumo das últimas 3 sessões do paciente Carlos."                 |
| **Financeiro**     | "Quanto gastei com despesas fixas até agora neste mês?"                     |
| **Cadastro**       | "Recebi os dados do novo paciente: Ana Costa, tel 11... cadastre para mim." |

---

> [!IMPORTANT]
> **Precisão das Respostas**: A Secretária IA busca dados reais do seu banco de dados. No entanto, em caso de ambiguidades (ex: dois pacientes com o mesmo nome), ela perguntará para confirmar antes de realizar qualquer ação destrutiva ou de alteração.

> [!TIP]
> **Dica de Especialista**: Trate a Secretária como uma estagiária altamente eficiente. Dê instruções claras e contextuais para obter os melhores resultados em automação de prontuários e agendamento.
