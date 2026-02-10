# Fluxo de Dados e Ciclo de Vida — PsicoSecretary (RorschApp)

Este documento descreve como os dados fluem entre as diferentes interfaces e agentes ao longo do ciclo de vida da consulta terapêutica.

## 1. Ciclo de Vida da Consulta (Timeline)

### Fase 1: Antes da Consulta (Preparação)

1. **Confirmação Automatizada**:
   - O **Motor de Políticas** dispara um pedido de confirmação (D-1/24h) via Bot para o PWA do Paciente.
   - O Paciente confirma ou solicita reagendamento.
2. **Relatório Pré-Consulta**:
   - O sistema agrupa: Histórico do Paciente + Notas da Última Consulta + Trackers de hábitos/sentimentos do PWA.
   - A **IA Especializada** gera uma "Sugestão de Abordagem" para o Terapeuta.
   - O Terapeuta visualiza no sistema ou exporta para **PDF**.

### Fase 2: Durante a Consulta (Execução)

1. **Interação Terapeuta-Paciente**:
   - O Terapeuta registra "Contratos" (combinados/exercícios) no sistema.
   - _Futuro_: Geração de insights em tempo real via streaming de áudio.

### Fase 3: Depois da Consulta (Digestão)

1. **Notas Rápidas (Terapeuta)**:
   - Registro instantâneo de percepções via áudio ou texto curto.
   - Fica em estado de **Rascunho (Draft)**.
2. **Expansão via IA**:
   - O Terapeuta revisa o rascunho. A IA auxilia a expandir os pontos baseado na abordagem (ex: TCC).
   - Após finalização, a IA preenche o **Prontuário** e atualiza o histórico de evolução.
3. **Sincronização com Paciente**:
   - Os contratos/exercícios tornam-se **Trackers dinâmicos** no PWA do Paciente.
   - O Paciente inicia o registro de hábitos/diário que alimentará a Fase 1 da próxima consulta.

## 2. Fluxo Financeiro e Contábil

```mermaid
sequenceDiagram
    participant P as Paciente (PWA)
    participant B as Backend (API)
    participant T as Terapeuta (Admin)
    participant C as Contador (Portal)

    P->>B: Realiza Pagamento (Pix/CC)
    B->>T: Notifica Recebimento
    B->>B: Gera rascunho de Extrato
    C->>B: Upload de Nota Fiscal (NF)
    B->>P: Disponibiliza NF para Download
    P->>B: Download de Relatório de IR (Anual)
```

## 3. Segurança e Sincronia de Dados

- **Trackers**: Sincronizados em tempo real entre PWA e Backend.
- **Notas de Diário**: Opção do paciente compartilhar ou manter privado.
- **Criptografia**: Todos os dados clínicos e notas de IA são criptografados (At-rest).
- **Anonimização**: Dados exportados para o Contador são anonimizados, focando apenas no valor e ID da transação.
