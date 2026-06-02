---
phase: 5-config-persistence-cleanup
type: context
---

# Phase 5: Config Persistence Cleanup

**Objective:** Corrigir os 4 problemas de persistencia de configuracoes identificados na auditoria de 2026-06-01.

**Context:** Auditoria revelou que configuracoes estao espalhadas em 3 camadas (banco, .env, codigo) sem contrato claro. Alem disso, ha duplicacao de modelos, RLS fragil em tabelas cross-tenant, e config de rotas hardcoded.

## Plans

| Plan | Objetivo | Esforco | Wave |
|------|----------|---------|-------|
| 05-01 | Consolidar `PsychologistSettings` duplicado | 15 min | 1 |
| 05-02 | Criar env var registry (`GET /admin/env-registry`) | 1h | 1 |
| 05-03 | Extrair `perspectiveAccess` para config file (Opcao B) | 20 min | 1 |
| 05-04 | RLS: restringir cross-tenant tables a SELECT-only para `anon` | 30 min | 1 |
| 05-05 | Corrigir race condition no save + backup dev data | 1h | 2 |

## Independence

Planos 05-01 a 05-04 sao independentes. 05-05 depende de 05-01 (PsychologistSettings consolidado).

## Descobertas da investigacao (05-05)

3 bugs encontrados que explicam perda de configuracoes:

1. **Race condition:** `Settings.vue` dispara 2 escritas paralelas na mesma coluna `psychologists.settings` jsonb
2. **`db reset` destrutivo:** Apaga auth.users + todos os dados sem aviso. seed.sql cria usuarios com UUIDs diferentes do mock auth
3. **Mock auth UUID orfao:** Apos db reset, UUID hardcoded em auth.py:168 nao bate com nenhum psychologist

## References

@.planning/STATE.md
@.planning/codebase/ARCHITECTURE.md
@.planning/codebase/STACK.md
