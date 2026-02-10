# Motor de Inteligência Artificial (RorschAI) — Especificações

Este documento detalha o funcionamento técnico e os requisitos de especialização dos agentes de IA da plataforma PsicoSecretary.

## 1. Visão Geral

A inteligência artificial não é um modelo genérico, mas um conjunto de **Agentes Especializados** que operam sob diretrizes clínicas específicas e contextos individuais de pacientes.

## 2. Especialização de Abordagem (Intake)

Cada terapeuta pode definir ou selecionar agentes baseados em abordagens (ex: TCC, Junguiana, Fenomenologia).

- **Mecanismo**: RAG (Retrieval-Augmented Generation) focado em documentos Markdown.
- **Material de Guideline**: Livros de técnica, protocolos de atendimento e guias de intervenção são carregados como "Knowledge Bases".
- **Comportamento**: A IA deve citar ou seguir a lógica da abordagem ao sugerir planos de ação no Relatório Pré-Consulta.

## 3. Personality & Humanization (Bot do Paciente)

O bot que interage com o paciente deve possuir uma personalidade:

- **Fluidez**: Conversa natural, evitando respostas robóticas ou pré-definidas.
- **Empatia**: Tons validados para situações terapêuticas.
- **Limitações**: Atuar apenas como suporte/triagem, nunca substituindo a intervenção do terapeuta.

## 4. Protocolos de Crise e Segurança

Este é o componente mais crítico do motor de IA.

- **Detecção de Risco**: Monitoramento contínuo de palavras-chave e sentimentos relacionados a autoexterminação, violência ou crises agudas.
- **Interrupção de Fluxo**: Em caso de detecção de risco, o Bot interrompe a conversa automatizada.
- **Ações Obrigatórias**:
  1. Notificação imediata ao terapeuta (Push/SMS).
  2. Apresentação de botões de discagem direta para serviços de emergência (ex: CVV 188, SAMU 192).
  3. Fornecimento de diretrizes de suporte imediato conforme a abordagem técnica configurada.

## 5. Fluxo de Brainstorming (Pós-Consulta)

O motor de IA funciona como um parceiro de pensamento para o terapeuta.

- **Conversão de Áudio**: Transcrição de notas rápidas pós-sessão.
- **Modo Draft**: A IA sugere uma expansão da nota ("O que a teoria diz sobre este relato?").
- **Validação Humana**: O terapeuta revisa, edita e confirma antes que a informação seja persistida no histórico oficial (Prontuário).

## 6. Sincronia de Trackers

A IA traduz os combinados de sessão em objetos técnicos:

- **Exemplo**: "Combinamos que você vai beber 2L de água".
- **Tradução**: Cria um `Tracker` no banco de dados do tipo `Counter`, com unidade `Litros` e meta `2.0`, visível instantaneamente no app do paciente.
