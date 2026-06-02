# Plano de Implementação - Definição de Horário Padrão do Paciente e Liberação na Alta

Este plano detalha a arquitetura, as alterações de modelo e a interface para implementar a funcionalidade de dia e horário padrão para consultas recorrentes de pacientes.

---

## 📅 Visão Geral & Decisões Arquiteturais

### 1. Gestão de Slots Recorrentes (Abordagem Híbrida de Mercado)
Para gerenciar a agenda dinâmica com sessões semanais fixas e remanejamentos esporádicos, utilizaremos uma abordagem híbrida altamente eficiente e performática:

1. **Definição de Horário Padrão no Perfil:** Salvamos no perfil do paciente o campo `default_appointment: { day_of_week: int, time: str }` (ex: `1` para segunda-feira, `"10:00"`).
2. **Geração Automatizada (Janela Móvel de 4 Semanas):** No momento em que o horário padrão é cadastrado ou editado, geramos agendamentos reais (`Appointment`) no banco para as próximas **4 semanas**.
   - Isso permite que o psicólogo veja as sessões concretas na agenda e faça remanejamentos pontuais facilmente (apenas alterando a data/hora daquela sessão específica sem afetar a recorrência).
3. **Detecção Dinâmica de Disponibilidade:** A tela de busca de slots vagos faz uma varredura cruzando:
   - O cadastro de expediente do psicólogo (`working_hours`).
   - Os slots padrões já reservados por outros pacientes ativos (`active: true` e `default_appointment` preenchido).
   - Bloqueios ou exceções pontuais já agendados para a semana selecionada.

---

## 🛠️ Detalhamento Técnico das Mudanças

### 1. Banco de Dados & Modelos (Backend)

#### [MODIFY] [patient.py](file:///Users/juliocezar/Dev/PsicoSecretary-/backend/app/models/patient.py)
* Adicionar campo no modelo `Patient` e `PatientCreate`:
  ```python
  default_appointment: Optional[Dict[str, Any]] = None  # {"day_of_week": int, "time": str}
  discharge_date: Optional[str] = None  # "YYYY-MM-DD" para alta clínica
  ```

#### [NEW] [endpoints de consulta de disponibilidade]
* Rota `GET /api/psychologists/{id}/slots/available`:
  - Retorna todos os slots vagos da semana cruzando a grade do psicólogo e excluindo horários padrão ocupados por pacientes ativos.

---

### 2. Interface do Usuário (Frontend) & UX Pro Max de Remanejamento

#### [MODIFY] [Novo Paciente e Edição de Paciente]
* **UX de Seleção de Slot:**
  - Grade visual interativa com dias da semana nas colunas e horários nas linhas.
  - Slots indisponíveis marcados claramente como **"Ocupado (Paciente X)"**.
  - Permissão para **forçar sobreposição** se o psicólogo explicitamente desejar.

#### [NEW] [UX Swap-or-Cancel Flow (Fluxo de Substituição Dinâmica)]
* Ao mover/remanejar uma consulta agendada para um slot que **não está vago** (ocupado por outra consulta do Paciente X):
  1. O sistema abre uma caixa de diálogo elegante e moderna (Toast ou Modal Contextual).
  2. Pergunta ao psicólogo: **"O slot de [Hora/Dia] está ocupado por [Paciente X]. Como deseja tratar a consulta substituída de [Paciente X]?"**
  3. **Opção 1: Remanejar:** A interface entra em modo de seleção visual, solicitando que o psicólogo clique em qualquer slot livre da agenda para realocar a consulta substituída de [Paciente X].
  4. **Opção 2: Descartar/Cancelar:** A consulta substituída de [Paciente X] é cancelada de forma definitiva apenas para aquela semana específica (mudando seu status para `cancelado` com motivo `"Substituído por remanejamento"`), sem afetar as sessões das semanas seguintes.

#### [NEW] [UX Control: Histórico de Ações (Undo/Redo - Ctrl/Cmd + Z)]
* Para garantir máxima segurança e controle sobre a flexibilização dinâmica da agenda:
  1. **Pilha de Histórico Local (Undo/Redo Stack):** A agenda manterá uma pilha de transações locais para as últimas ações realizadas (remanejamentos, substituições, cancelamentos).
  2. **Atalhos Globais:** Implementação de escuta a eventos de teclado:
     - `Ctrl + Z` / `Cmd + Z` para desfazer a última ação.
     - `Ctrl + Y` / `Cmd + Shift + Z` para refazer.
  3. **Controle Visual na Toolbar:** Inclusão de botões de setas super elegantes ("Desfazer" e "Refazer") na barra superior da agenda, com estados visuais habilitados/desabilitados correspondentes ao tamanho da pilha de histórico.
  4. **Sincronização com o Banco:** Ao desfazer/refazer, o frontend dispara as chamadas de API correspondentes de forma transparente e exibe um Toast de confirmação (ex: *"Agendamento desfeito com sucesso"*).

#### [MODIFY] [Alta Clínica / Finalização de Tratamento]
* Ao registrar a alta, o psicólogo escolhe a data de término do ciclo.
* O sistema remove qualquer agendamento recorrente após a data de alta e limpa o `default_appointment` do paciente, liberando o slot na grade imediatamente.

---

## ✅ Plano de Verificação (Fase X)

### Testes Automatizados
- Verificar se a inativação/alta de um paciente libera com sucesso o slot no endpoint `/available`.
- Testar a validação de formato do campo `default_appointment`.

### Testes Manuais
1. Criar novo paciente selecionando Terça-feira às 14:00.
2. Abrir o cadastro de outro paciente e conferir se Terça-feira às 14:00 aparece como **Ocupado**.
3. Aplicar alta clínica no primeiro paciente e reabrir o seletor para validar o slot liberado.
4. Simular o arrastar/mover de uma consulta para um slot ocupado no frontend e validar o acionamento do fluxo **Swap-or-Cancel** (remanejando com clique ou descartando).
5. Realizar modificações consecutivas na agenda e pressionar `Cmd + Z` / `Ctrl + Z` para atestar a restauração correta do estado anterior e atualização no banco.
