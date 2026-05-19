# Phase 1: Fundação Supabase + Auth + Inventário - Context

**Gathered:** 2026-05-19
**Status:** Ready for planning

## Phase Boundary

Setup do Supabase local (CLI + Docker), inventário das collections Firestore necessárias para Fase 1 e 2, modelagem do schema PostgreSQL base (psychologists, patients), autenticação via Supabase Auth substituindo Firebase Auth completamente, e RLS multi-tenant em todas as tabelas.

## Implementation Decisions

### Inventário Firestore

- **D-01:** Mapear apenas collections das Fases 1 e 2 (auth, psychologists, patients, appointments, billing). Collections de features clínicas (clinical_notes, supervision, etc.) serão mapeadas quando a Fase 4 iniciar.
- **D-02:** Abordagem híbrida para dados aninhados: dados estruturados (agenda, financeiro) viram tabelas normalizadas com FK. Dados clínicos e de configuração (notas de evolução, metadados) ficam como JSONB no PostgreSQL inicialmente, com possibilidade de normalização futura.

### Modelagem PostgreSQL

- **D-03:** Todas as PKs usam UUIDv4 gerado via `gen_random_uuid()`. Compatível com Firestore (já usa UUIDs) e padrão Supabase.
- **D-04:** RLS minimalista: uma policy por operação (SELECT/INSERT/UPDATE/DELETE) por tabela. Ex: "Psychologists can SELECT their own patients". Simples de auditar e testar.
- **D-05:** Timestamps padrão Supabase: `created_at TIMESTAMPTZ DEFAULT now()`, `updated_at TIMESTAMPTZ DEFAULT now()` com trigger auto-update. Sem soft-delete no schema — aplicação decide.

### Estratégia Auth

- **D-06:** Substituição total do Firebase Auth pelo Supabase Auth em uma etapa. Remover Firebase Admin SDK (`firebase_admin`) e Firebase Client SDK (`firebase/auth`) completamente. Sem período de co-existência — zero usuários reais em produção = zero risco.
- **D-07:** Verificação de tokens JWT no backend FastAPI via `supabase.auth.get_user(token)`. Dependência: supabase-py (já necessário para acesso a dados).

### Ambiente de Desenvolvimento

- **D-08:** Remover sistema MOCK_AUTH atual. Usar Supabase local com emails/passwords reais + Inbucket para captura de emails de verificação. `seed.sql` cria usuários de teste. Mais próximo de produção.
- **D-09:** Stacks Docker separados: Supabase CLI gerencia seu próprio docker-compose. Evolution API mantém `docker/evolution/docker-compose.yml` separado. Sem acoplamento, sem conflitos de porta/rede.

### Claude's Discretion

Nenhuma área delegada — todas as decisões foram feitas pelo usuário.

## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project-level
- `.planning/PROJECT.md` — Contexto completo: Core Value, Constraints, Key Decisions, Stack atual
- `.planning/REQUIREMENTS.md` — 33 requisitos com REQ-IDs e traceability para fases
- `.planning/ROADMAP.md` — Estrutura completa de 5 fases
- `.planning/STATE.md` — Estado atual do projeto e decisões recentes

### Research
- `.planning/research/STACK.md` — Stack recomendado: supabase-py, PGMQ, PKCE flow
- `.planning/research/ARCHITECTURE.md` — Decisões: one-shot migration, service role backend, RLS defesa em profundidade
- `.planning/research/FEATURES.md` — Table stakes, differentiators, dependency graph
- `.planning/research/PITFALLS.md` — 8 pitfalls críticos (RLS silent deny, ASAAS idempotência, LGPD)
- `.planning/research/SUMMARY.md` — Síntese das 4 pesquisas

### Codebase maps
- `.planning/codebase/STACK.md` — Stack atual: Python/FastAPI, Vue/Vite, Firebase, Agno
- `.planning/codebase/ARCHITECTURE.md` — Arquitetura atual: API→Service→Model, AI agents, padrões
- `.planning/codebase/INTEGRATIONS.md` — Integrações atuais: Firebase Auth, Firestore, Evolution API, OpenAI

### Migration planning
- `.planning/notes/supabase-migration-strategy.md` — Estratégia de migração documentada
- `.planning/todos/pending/setup-supabase-auth.md` — Tarefas pendentes de auth
- `.planning/todos/pending/firestore-postgresql-inventory.md` — Tarefas pendentes de inventário

## Existing Code Insights

### Reusable Assets
- **Backend models** (`backend/app/models/`): Estrutura Pydantic existente pode ser adaptada para SQLAlchemy/supabase-py mantendo nomes de campos e validações
- **API routers** (`backend/app/api/`): Estrutura de rotas FastAPI por domínio — manter mesma organização, trocar FirebaseService por Supabase queries
- **Auth service** (`backend/app/services/auth.py`): Estrutura de `get_current_user()` como FastAPI Depends — trocar Firebase token verification por supabase-py
- **Frontend auth composable** (`useAuth`): Estrutura de estado reativo — trocar `onAuthStateChanged` por `supabase.auth.onAuthStateChange`

### Established Patterns
- Backend: Router → Service → Model → Data (manter, trocando camada Data)
- Frontend: Composable pattern com Vue 3 Composition API (manter)
- Auth: FastAPI Depends injection (manter assinatura, trocar implementação)
- Service role no backend para bypass RLS quando necessário

### Integration Points
- **Backend auth:** `get_current_user()` em `backend/app/services/auth.py:27` — substituir Firebase Admin por supabase-py
- **Frontend auth:** `onAuthStateChanged` em `frontend/src/router/index.ts` — substituir por Supabase auth listener
- **API client:** `frontend/src/services/api.ts` — trocar Firebase ID token por Supabase access token no header Authorization
- **FirebaseService:** `backend/app/services/firebase.py` — referência para interface CRUD, será substituído por queries PostgreSQL

## Specific Ideas

Nenhuma referência específica mencionada — padrões e abordagens padrão do Supabase são aceitáveis.

## Deferred Ideas

Nenhuma. Discussão permaneceu dentro do escopo da fase.

---

*Phase: 1-Fundacao-Supabase-Auth-Inventario*
*Context gathered: 2026-05-19*
