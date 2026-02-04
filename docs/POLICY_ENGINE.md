# Motor de Políticas (Policy Engine) — RorschApp

## 1. Visão Geral

O Motor de Políticas é o núcleo do SaaS que decide o comportamento do sistema baseado em templates parametrizáveis por terapeuta. Ele remove a rigidez do código (hardcoding) e permite flexibilidade comercial.

## 2. Parâmetros do Template (v1)

### Janelas e Prazos

- `confirmação_janela_d1`: Booleano (Padrão: True).
- `confirmação_horario_disparo`: String/Cron (Padrão: dinâmico/sem horário fixo).
- `cancelamento_sem_penalidade_horas`: Inteiro (Padrão: 24h).
- `link_onboarding_expira_dias`: Inteiro (Padrão: 7).
- `aceite_contrato_prazo_dias`: Inteiro (Padrão: 5).

### Reposição (Rescheduling)

- `reposicao_mesma_semana`: Booleano (Padrão: True).
- `reposicao_limite_semana_seguinte_dias`: Inteiro (Padrão: 3).
- `reposicao_max_consultas_dia`: Inteiro (Padrão: 1).
- `reposicao_bloquear_feriados`: Booleano (Padrão: True).

### Férias e Suspensões

- `ferias_retroativas_permitidas`: Booleano (Padrão: True).
- `ferias_retroativas_limite_dias`: Inteiro (Padrão: 7).
- `ferias_exige_aprovacao_terapeuta`: Booleano (Padrão: False - automático com opção de reverter).
- `suspensao_proporcional_pacote`: Booleano (Padrão: True se ≥50% das sessões afetadas).

## 3. Lógica de Decisão (Pseudo-código)

### Cancelamento

```python
if (horas_para_consulta < politica.cancelamento_sem_penalidade_horas):
    if (modalidade == 'pacote'):
        aplicar_sessao_perdida()
    else:
        cobrar_taxa_cancelamento()
else:
    permitir_reposicao()
```

### Reposição

```python
def validar_reposicao(paciente, novo_slot, politica):
    if (novo_slot.dia == hoje and politica.reposicao_max_consultas_dia == 1):
        return False
    if (novo_slot.is_feriado and politica.reposicao_bloquear_feriados):
        return False
    return True
```

## 4. Versionamento de Políticas

- Mudanças em uma política **não afetam retroativamente** consultas já marcadas.
- O sistema salva o `policy_snapshot_id` em cada compromisso no momento da criação.
