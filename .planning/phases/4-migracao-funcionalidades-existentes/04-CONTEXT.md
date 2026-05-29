# Phase 4: Migracao de Funcionalidades Existentes - Context

**Gathered:** 2026-05-29
**Status:** Ready for planning

## Phase Boundary

Migrar funcionalidades clinicas e financeiras restantes de Firebase/Firestore para Supabase/PostgreSQL, completando a transicao definitiva. Escopo: notas de evolucao clinica, supervisao clinica, financeiro completo (registros, despesas recorrentes, saldos), AI agents, sistema de convites.

Firebase Admin SDK deve ser completamente removido do backend ao final desta fase.

## Implementation Decisions

### Estrategia de Migracao

- **D-01:** Migrar por camada de complexidade, na ordem: convites e despesas recorrentes → financeiro → notas clinicas → supervisao → AI agents. Features mais simples primeiro para estabelecer e validar o padrao de migracao antes de enfrentar as complexas.

### Refatoracao de Codigo Legado

- **D-02:** Hibrido. Refatorar admin.py (137KB) em sub-routers por dominio durante a migracao. supervision.py (44KB) e finance.py (75KB) migrar sem refatorar — trocar apenas a camada de dados (FirebaseService → supabase-py), mantendo a estrutura atual dos arquivos.

### Modelagem de Notas Clinicas

- **D-03:** JSONB + pgvector. Estrutura: colunas normalizadas para metadados (`patient_id`, `psychologist_id`, `created_at`, `updated_at`, `type`) + coluna `body JSONB` para o conteudo da nota + coluna `embedding vector(1536)` para busca semantica. Extension `vector` habilitada na migration inicial. Embeddings gerados via OpenAI/DeepSeek embedding API no momento do salvamento da nota (~$0.0001/nota). Geração ativa desde o inicio — sem fase preparatoria.
- **D-03a:** Por que pgvector desde o dia 1: evita refatoracao em funcionalidade sensivel. Ganhos: RAG para AI agents (pre-consulta puxa notas semanticamente relevantes), busca semantica na supervisao ("casos com abandono de tratamento"), pattern matching cross-patient. Custo trivial (~$0.01-0.05/mes com volume baixo de MVP).

### Migracao dos AI Agents

- **D-04:** Migrar implementacao das tools em `agents/tools/` para usar supabase-py em vez de FirebaseService. Manter Agno framework, SecretaryOrchestrator e agents especializados (clinical, finance, patient_care, scheduling) com estrutura intacta. AI agents sao o ultimo item na sequencia de migracao — dependem de todas as APIs e dados ja estarem no Supabase.

### Claude's Discretion

Nenhuma area delegada — todas as decisoes foram feitas pelo usuario.

</decisions>

## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project-level
- `.planning/PROJECT.md` — Core Value, Constraints, Key Decisions, Stack atual
- `.planning/REQUIREMENTS.md` — AI-01 a SUP-02 mapeados para Fase 4
- `.planning/ROADMAP.md` — Fase 4: Migracao de Funcionalidades Existentes
- `.planning/STATE.md` — Estado atual (Fase 3 completa, 60%)

### Phase 1-3 context (carry-over decisions)
- `.planning/phases/1-fundacao-supabase-auth-inventario/1-CONTEXT.md` — D-01 a D-09 (auth, schema UUIDv4, RLS, JSONB para dados clinicos, multi-tenant)
- `.planning/phases/2-mvp-core-agenda-cobranca/2-CONTEXT.md` — D-10 a D-17 (appointments, status workflow, billing, ASAAS)
- `.planning/phases/3-mensageria-whatsapp/03-CONTEXT.md` — D-01 a D-14 (WhatsApp, Evolution API, templates, chat, outbox, APScheduler)

### Codebase maps
- `.planning/codebase/ARCHITECTURE.md` — Arquitetura atual: API→Service→Model, AI agents, padroes, anti-padroes
- `.planning/codebase/STRUCTURE.md` — Estrutura de diretorios, naming conventions, onde adicionar codigo novo
- `.planning/codebase/INTEGRATIONS.md` — Firebase Auth, Firestore, Evolution API, OpenAI, DeepSeek

### Firebase legado (referencia para migracao)
- `backend/app/services/firebase.py` — FirebaseService CRUD wrapper (interface a ser substituida)
- `backend/app/services/auth.py` — Firebase token verification (ja migrado na Fase 1)
- `backend/app/api/admin.py` — 137KB, rota a ser refatorada (D-02)
- `backend/app/api/finance.py` — 75KB, migrar sem refatorar (D-02)
- `backend/app/api/supervision.py` — 44KB, migrar sem refatorar (D-02)

### AI subsystem
- `backend/app/agents/orchestrator.py` — SecretaryOrchestrator (Agno Teams)
- `backend/app/agents/specialized/` — 4 agents especializados (clinical, finance, patient_care, scheduling)
- `backend/app/agents/tools/` — 9 tool modules que acessam Firestore (a serem migrados para supabase-py)
- `backend/app/services/ai_execution.py` — AI execution com deadline/retry
- `backend/app/services/ai_model_factory.py` — Model creation factory

## Existing Code Insights

### Reusable Assets
- **Supabase client** (`backend/app/services/supabase.py`): Singleton `get_supabase_client()` — ja estabelecido nas Fases 1-3, reutilizar em toda a migracao
- **Auth service** (`backend/app/services/auth.py`): `get_psychologist_id()` como FastAPI Depends — reutilizar
- **Padrao CRUD** (`backend/app/api/patients.py`): Padrao supabase-py CRUD ja validado — replicar para notas clinicas, supervisao, financeiro
- **WhatsAppService** (`whatsapp_service.py`): Evolution API client — reutilizar (crisis detection AI-03)
- **APScheduler** (`main.py`): Jobs configurados — reutilizar para tarefas financeiras recorrentes

### Established Patterns
- Backend: Router → supabase-py query → Pydantic model (manter em todas as features migradas)
- Frontend: Composable pattern com Vue 3 Composition API (manter)
- Auth: FastAPI Depends injection via `get_psychologist_id()` (manter)
- Multi-tenant: `psychologist_id` em toda query e tabela, RLS (manter)
- Scheduler: APScheduler com jobs registrados condicionalmente via env vars (manter)

### Integration Points
- **FirebaseService** (`firebase.py`): TODO o codigo legado referencia este singleton. Migracao significa trocar cada chamada `firebase_service.create(...)` por `supabase.table(...).insert(...).execute()`
- **Agno tools** (`agents/tools/`): Cada tool acessa Firestore via FirebaseService ou via API HTTP. Migrar tools para usar supabase-py diretamente.
- **Frontend api.ts**: Frontend usa Firebase ID token no header Authorization — ja migrado para Supabase access token nas Fases 1-3
- **pgvector**: Nova dependencia. `create extension vector` na migration inicial. Coluna `embedding` na tabela `clinical_notes`.

## Specific Ideas

- **admin.py refatoracao**: Seguir padrao que `admin/` e `finance/` ja iniciaram — sub-routers por dominio com `_shared.py` para helpers comuns
- **Embedding model**: Usar `text-embedding-3-small` (OpenAI, 1536 dims, $0.00002/1K tokens) — custo/beneficio otimo para volume clinico. Via `ai_model_factory.py` para manter compatibilidade com DeepSeek se necessario
- **Ordem exata de migracao**: convites → despesas recorrentes → registros financeiros → saldos/balances → notas clinicas + pgvector → supervisao → AI agent tools

## Deferred Ideas

- Refatoracao completa de supervision.py e finance.py — postergado para fase futura de qualidade/cleanup
- Migracao para WhatsApp Cloud API oficial (Meta) — futuro, quando necessario
- Patient PWA (PAT-V2-01) e self-scheduling (PAT-V2-02) — Fase 5 (Multi-tenant SaaS)
- Automated billing (FIN-V2-01) e financial dashboard (FIN-V2-02) — Fase 5

---

*Phase: 4-Migracao-Funcionalidades-Existentes*
*Context gathered: 2026-05-29*
