# Phase 1: Fundação Supabase + Auth + Inventário - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-05-19
**Phase:** 1-fundacao-supabase-auth-inventario
**Areas discussed:** Inventário Firestore, Modelagem PostgreSQL, Estratégia Auth, Ambiente de dev

---

## Inventário Firestore

| Option | Description | Selected |
|--------|-------------|----------|
| Todas de uma vez | Mapear TODAS as 22 collections no schema agora | |
| Só Fase 1+2 | Mapear apenas collections de Auth, Patients, Appointments, Billing | ✓ |
| Mínimo viável | Só users, psychologists, patients | |

**User's choice:** Só Fase 1+2 (Recomendado)
**Notes:** Collections de features clínicas mapeadas na Fase 4.

### Sub-decision: Dados aninhados

| Option | Description | Selected |
|--------|-------------|----------|
| JSONB inicial | Arrays/objetos viram JSONB. Normalizar depois se necessário | |
| Sempre normalizar | Toda estrutura aninhada vira tabela relacional | |
| Híbrido | Dados clínicos JSONB, estruturados normalizados | ✓ |

**User's choice:** Híbrido
**Notes:** Dados de agenda e financeiro como tabelas. Notas clínicas como JSONB.

---

## Modelagem PostgreSQL

| Option | Description | Selected |
|--------|-------------|----------|
| UUIDv4 | UUID padrão via gen_random_uuid() | ✓ |
| UUIDv7 | UUID temporalmente ordenável | |
| TEXT com prefixo | IDs legíveis tipo pat_abc123 | |

**User's choice:** UUIDv4 (Recomendado)

### Sub-decision: RLS

| Option | Description | Selected |
|--------|-------------|----------|
| Minimalista | Uma policy por operação por tabela | ✓ |
| Granular | Policies separadas por papel | |
| Via função | Security definer functions centralizadas | |

**User's choice:** Minimalista (Recomendado)

### Sub-decision: Timestamps

| Option | Description | Selected |
|--------|-------------|----------|
| Padrão Supabase | created_at/updated_at com trigger | ✓ |
| Manual | Aplicação controla | |
| Híbrido | Com deleted_at para soft-delete | |

**User's choice:** Padrão Supabase (Recomendado)

---

## Estratégia Auth

| Option | Description | Selected |
|--------|-------------|----------|
| Substituição total | Remover Firebase Auth completamente | ✓ |
| Co-existência temporária | Ambos ativos por período | |

**User's choice:** Substituição total (Recomendado)
**Notes:** Zero usuários reais = zero risco. Sem dual-auth.

### Sub-decision: Verificação JWT

| Option | Description | Selected |
|--------|-------------|----------|
| supabase-py | auth.get_user(token) | ✓ |
| JWT manual | PyJWT + JWT secret | |
| Ambos | supabase-py primário, JWT fallback | |

**User's choice:** supabase-py (Recomendado)

---

## Ambiente de dev

| Option | Description | Selected |
|--------|-------------|----------|
| Supabase local real | Remover MOCK_AUTH, usar Supabase + Inbucket | ✓ |
| Manter MOCK_AUTH | Adaptar bypass para Supabase | |
| Ambos | MOCK_AUTH via env, Supabase padrão | |

**User's choice:** Supabase local real (Recomendado)
**Notes:** seed.sql para usuários de teste. Inbucket captura emails.

### Sub-decision: Docker

| Option | Description | Selected |
|--------|-------------|----------|
| Dois stacks separados | Supabase CLI + Evolution separados | ✓ |
| Stack unificado | Tudo no mesmo docker-compose | |

**User's choice:** Dois stacks separados (Recomendado)

---

## Claude's Discretion

Nenhuma área delegada. Todas as decisões foram feitas pelo usuário.

## Deferred Ideas

Nenhuma. Discussão permaneceu dentro do escopo da fase.
