# Architecture Research: PsicoSecretary Supabase Migration

**Date:** 2026-05-19
**Confidence:** HIGH

## Five Core Architecture Patterns

### 1. Direct Supabase Integration (One-Shot Migration)
- Conexão direta e nativa do backend (FastAPI) ao Supabase via `SupabaseClient` com `service_role`.
- Sem camada de roteamento complexa (`DataAdapter`), escrita dupla (`dual-write`) ou feature flags de banco.
- Migração única (one-shot) de dados de teste existentes do Firestore para o Supabase no início das fases correspondentes.

### 2. Service Role + RLS Defense in Depth
- FastAPI detém a chave `service_role` (bypass RLS) para todas as operações críticas do backend.
- RLS policies DEFINIDAS em TODAS as tabelas — defesa sólida contra qualquer exposição acidental da `anon_key` no frontend.
- Auth Hook injeta `psychologist_id` nos JWT claims do Supabase Auth.
- Frontend NEVER utiliza a chave `service_role`.

### 3. PGMQ for Async Processing
- Filas PostgreSQL-native (`pgmq`) para tarefas assíncronas: pagamentos ASAAS, disparos WhatsApp e retries.
- Zero infraestrutura externa de fila (sem Redis ou RabbitMQ).
- Semântica *exactly-once*, visibility timeout e dead-letter queue (DLQ) nativas no PostgreSQL.

### 4. Pure Supabase Auth
- Autenticação de usuários baseada exclusivamente no Supabase Auth (email e senha).
- Middleware no FastAPI valida apenas JWTs emitidos pelo Supabase Auth.
- Substituição direta e definitiva do Firebase Auth no Frontend e no Backend desde o dia 1.

### 5. SupabaseClient Singleton
- Backend: `SupabaseClient(service_role)` como singleton injetável via dependência no FastAPI.
- Frontend: `SupabaseClient(anon_key)` via composable/plugin do Vue 3.

## Component Boundaries

| Component | Talks To | Via |
|-----------|----------|-----|
| FastAPI Router | Service Layer | Direct call |
| Service Layer | SupabaseClient | supabase-py (service_role) |
| Service Layer | PGMQ | SQL via asyncpg |
| WhatsApp Worker | Evolution API | HTTP REST |
| ASAAS Worker | Supabase (payments) | supabase-py |
| Frontend | FastAPI only | HTTP REST + Bearer JWT |
| Frontend Auth | Supabase Auth | JS SDK (signup/login only) |

## Data Flow

```
[Vue Frontend] → supabase.auth.signInWithPassword() → JWT
[Vue Frontend] → fetch('/api/patients', Authorization: Bearer JWT)
[FastAPI] → verify_jwt(token) → extract psychologist_id
[FastAPI] → Service Layer → SupabaseClient(service_role)
[SupabaseClient] → PostgreSQL (with RLS bypassed by service_role)
```

## Anti-Patterns
- **Direct Supabase JS client mutations from frontend** — bypassa a lógica de negócio e validações. Toda e qualquer mutação deve ser feita via endpoints FastAPI.
- **Dual-write database synchronization** — complexidade e latência desnecessárias para sistemas em desenvolvimento pré-produção.
- **No dead-letter queue** — *poison pills* bloqueiam filas. Sempre manter DLQ estruturada no PGMQ.
- **RLS as optional** — RLS deve ser ativada e validada em TODAS as tabelas, mesmo com o backend usando `service_role`.
- **Monolithic admin.py** — carregar funções monolíticas legadas. Devem ser refatoradas em services modulares durante a migração de cada domínio.

## Build Order (4 Phases, 15 Steps)

### Phase 1: Foundation
1. Inicialização do Supabase CLI + Docker local.
2. Criação do `SupabaseClient` singleton no backend (FastAPI).
3. Modelagem do Schema básico (`psychologists` + `patients`) com RLS ativa.
4. Configuração do Supabase Auth no Frontend e middleware de verificação de JWT no Backend.

### Phase 2: Core Features
5. CRUD de pacientes diretamente via Supabase no Backend e integração no Frontend.
6. Schema e CRUD de Agendamentos (`appointments`).
7. Endpoints de Agenda/Calendário estruturados.
8. Registro de presenças e lógica de cálculo de cobrança (pacotes e consultas avulsas).
9. Integração com o gateway de pagamento ASAAS (webhook e processamento).

### Phase 3: Communications & One-shot Migration
10. Setup do PGMQ no PostgreSQL local.
11. Worker de disparos WhatsApp integrado com Evolution API.
12. Script único de migração (one-shot) para transferir dados de teste e notas clínicas do Firestore para o Supabase.

### Phase 4: Cleanup & Transition
13. Virada de chave definitiva no Frontend (remoção do SDK do Firebase).
14. Remoção completa do SDK do Firestore e código de suporte do Firebase no Backend.
15. Validação de ponta a ponta com testes integrados e auditoria de segurança.

