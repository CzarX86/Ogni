# Especificação de IA — RorschApp

## 1. Escopo e Governança

A RorschApp utiliza IA (LLMs e Speech-to-Text) para auxiliar o terapeuta, sem nunca substituir o julgamento clínico. Todas as produções de IA devem ser marcadas como "Gerado por IA" e exigem aprovação humana para se tornarem registros oficiais.

## 2. Componentes de IA

### AI-PRE — Relatório Pré-consulta

- **Objetivo**: Compilar contexto para o terapeuta.
- **Entradas**:
  - Histórico de sessões (evolução).
  - Status de contratos terapêuticos e trackers.
  - Entradas no diário/hábitos do paciente.
- **Saída**: Resumo estruturado (PDF opcional) com insights baseados na abordagem técnica do terapeuta.

### AI-POST — Expansão de Draft

- **Objetivo**: Transformar notas rápidas em prontuário formal.
- **Entradas**: Áudio gravado ou nota curta escrita pelo terapeuta.
- **Processamento**:
  - Transcrição (se áudio).
  - Expansão usando templates clínicos (ex.: Anamnese, Evolução).
- **Fluxo**: Draft gerado -> Exibido para o terapeuta -> Edição manual -> Aprovação -> Registro no Prontuário.

### AI-CH — Chat de Triagem

- **Objetivo**: Responder dúvidas administrativas e coletar dados simples.
- **Guardrails**:
  - Proibido dar aconselhamento clínico.
  - Proibido prescrever ou diagnosticar.
  - **Detecção de Crise**: Identificação de termos de risco (suicídio, autoagressão, urgência).
  - **Escalonamento**: Interrupção imediata da automação e redirecionamento para humano/canais de ajuda.

### AI-TRACK — Geração de Trackers

- **Objetivo**: Transformar objetivos da consulta em itens de acompanhamento.
- **Exemplo**: "O paciente concordou em anotar momentos de ansiedade" -> Criação automática de um Tracker "Diário de Ansiedade" no PWA.

## 3. Rastreabilidade e Auditoria

- O sistema registra: `prompt_version`, `raw_input_hash`, `llm_model_id`, `therapist_edits_diff`.
- Registro formal de que o terapeuta revisou e aprovou o conteúdo.
