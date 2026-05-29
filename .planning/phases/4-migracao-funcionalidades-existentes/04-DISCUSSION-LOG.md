# Phase 4: Migracao de Funcionalidades Existentes - Discussion Log

**Date:** 2026-05-29
**Mode:** discuss (default)

## Areas Discussed

### 1. Estrategia de Migracao

**Decision:** Por camada de complexidade (D-01)

Ordem definida: convites e despesas recorrentes → financeiro → notas clinicas → supervisao → AI agents.

Racional: features mais simples primeiro estabelecem e validam o padrao de migracao antes de enfrentar as complexas (supervisao 44KB, AI agents com Agno). Cada feature migrada reduz a superficie de dependencia do FirebaseService.

### 2. Refatoracao de Rotas Monoliticas

**Decision:** Hibrido (D-02)

- **admin.py (137KB):** Refatorar em sub-routers durante migracao. Seguir padrao que `admin/` e `finance/` ja iniciaram.
- **supervision.py (44KB):** Migrar sem refatorar. Trocar apenas FirebaseService → supabase-py.
- **finance.py (75KB):** Migrar sem refatorar. Trocar apenas FirebaseService → supabase-py.

Racional: admin.py e o pior caso (137KB, 114 funcoes, mais complexo) — refatorar durante migracao evita acumular mais divida. Os outros sao menores e a refatoracao pode esperar fase de cleanup.

### 3. Modelagem de Notas Clinicas

**Decision:** JSONB + pgvector com embedding ativo desde o inicio (D-03, D-03a)

Estrutura: colunas normalizadas para metadados + `body JSONB` + `embedding vector(1536)`.

Ganhos identificados:
- RAG para AI agents (pre-consulta com contexto semantico de notas passadas)
- Busca semantica na supervisao ("casos com abandono de tratamento")
- Pattern matching cross-patient (perfis similares para referencia clinica)

Custo: ~$0.01-0.05/mes em embeddings (volume MVP). pgvector extension disponivel nativamente no Supabase.

Usuario decidiu por embedding ativo desde o dia 1 para evitar refatoracao futura em funcionalidade sensivel (notas clinicas sao o core do trabalho da psicologa).

### 4. Migracao dos AI Agents

**Decision:** Migrar tools, manter Agno (D-04)

Atualizar implementacao das tools em `agents/tools/` para usar supabase-py. Manter Agno framework, SecretaryOrchestrator e agents especializados com estrutura intacta.

AI agents sao o ultimo item na sequencia — dependem de todas as APIs e dados estarem no Supabase. Nao ha urgencia pois todos estao quebrados durante a migracao Firebase→Supabase (esperado).

---

*Discussion completed: 2026-05-29*
