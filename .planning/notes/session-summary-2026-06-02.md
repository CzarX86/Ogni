---
title: "Session summary — Auth hardening, debug resolutions, architecture intel"
date: 2026-06-01
context: "Continuação de session-summary-2026-06-01.md. Debug 500 WhatsApp + auth hardening + intel extraction."
---

# Session Summary: Auth Hardening + Architecture Intel

## Origem

Usuário reportou congelamento na tela de login WhatsApp. Diagnóstico revelou cascata de 3 falhas. Sessão evoluiu para hardening do sistema de auth, criação de scripts de recuperação, e extração de aprendizados.

## Debug: WhatsApp login 500 cascade

### Sintoma
Login.vue:220 verify-code OK → setSession authUser: undefined → router.push /agenda → redirect /login → loop infinito.

### Root cause (3 camadas)

1. **Trigger `on_auth_user_created`** → `handle_new_user()` faz `INSERT INTO psychologists (email)` com `new.email = NULL` (WhatsApp users não têm email). Coluna `email` tinha `NOT NULL`. Transação revertida → GoTrue retorna 500.

2. **Fallback `schema("auth")`** → `supabase.schema("auth").table("users")` envia header `Accept-Profile: auth`, mas schema `auth` não está em `config.toml` schemas (`["public", "graphql_public"]`). PostgREST retorna 406.

3. **UUID aleatório** → `str(uuid.uuid4())` como fallback final. JWT tem `sub` que não existe em `auth.users` nem `psychologists`. Router guard não encontra psicólogo → redirect loop.

### Fixes aplicados

**Migration 00025** (`supabase/migrations/00025_fix_whatsapp_auth_trigger.sql`):
- `ALTER TABLE psychologists ALTER COLUMN email DROP NOT NULL`
- `handle_new_user()` usa `COALESCE(new.email, '')`
- Nova função RPC `find_user_by_phone(phone_number)` para buscar UUID no `auth.users`

**Backend** (`backend/app/api/auth_public.py:480-491`):
- Fallback `schema("auth")` trocado por `supabase.rpc("find_user_by_phone", ...)`
- `except Exception:` silencioso → `logger.error(...)` com máscara do telefone
- Warning quando cai no UUID aleatório

**Script** (`scripts/create_dev_user.py`):
- Recria owner user após `db reset`
- Usa `supabase.auth.admin.create_user()` com `email_confirm: True`
- Verifica trigger, psychologist record, role resolution

## Debug: psychologist-email-empty (resolvido em outro chat)

Pydantic `EmailStr` rejeita string vazia `''` do banco (WhatsApp users).
- Fix: `schemas.py` field_validator + `psychologists.py` _sanitize helper + migration 00026 nullif()

## Debug: ui-preferences-401 (resolvido em outro chat)

Local Supabase assina JWT com ES256, backend só validava HS256.
- Fix: `auth.py` JWKS fetch + ES256/RS256 verification + caching

## Debug: integrations-qrcode-not-loading (resolvido em outro chat)

`AUTH_WHATSAPP_INSTANCE_NAME` não configurada.
- Fix: adicionado `AUTH_WHATSAPP_INSTANCE_NAME=ogni-auth` ao `.env`

## Auth system (documentado)

### Fluxos de auth
1. **Dev bypass**: `MOCK_AUTH=1` → hardcoded uid `2aeb61ac-da77-4496-bc8f-bfdba092623b` (email: julio.cezar777@gmail.com)
2. **Email**: Supabase Auth → ES256 JWT → backend verifica via JWKS
3. **WhatsApp OTP**: `/auth/whatsapp/request-code` → `/auth/whatsapp/verify-code` → custom HS256 JWT (24h TTL, sem refresh)

### Role resolution
`_resolve_user_role()` em `auth.py`:
1. Query `psychologists.role` (coluna não existe ainda — fallback sempre)
2. Bootstrap owner emails (`julio.cezar777@gmail.com`, `admin@psicosecretary.com`)
3. JWT `app_metadata.role` (default: `"psychologist"`)

### Fragilidades conhecidas
- Custom JWT sem refresh token (24h fixo)
- `psychologists` sem coluna `role` (depende de bootstrap emails)
- `db reset` wipeia todos os usuários
- `except Exception:` silenciosos escondem erros reais

## Verificação: Login vs Cadastro

Botões "Login" e "Cadastro" no `Login.vue` chamam o mesmo `handleAuth()`, mas diferenciam-se corretamente via `isSignup` → `currentWhatsappPurpose()` → parâmetro `purpose` (`'login'` / `'signup'`). Comportamento intencional para phone-based auth. O congelamento era 100% causado pelo 500 cascade.

## Arquivos modificados

```
 M .planning/STATE.md                                     # Auth hardening section + risks + intel
 M .planning/debug/verify-code-500-create-user.md         # status: diagnosed → resolved + fix details
 M .planning/debug/verify-code-authUser-undefined.md      # status: investigating → resolved
 A supabase/migrations/00025_fix_whatsapp_auth_trigger.sql # nullable email + handle_new_user + find_user_by_phone
 M backend/app/api/auth_public.py                         # RPC fallback + logging
 A scripts/create_dev_user.py                             # Dev user recovery after db reset
```

## Intel (em progresso — agentes background)

- `.planning/intel/auth-system.md` — arquitetura completa de auth
- `.planning/intel/database-triggers.md` — triggers e fragilidades
- `.planning/intel/failure-patterns.md` — padrões de falha conhecidos
- `.planning/intel/architecture.md` — arquitetura full-stack

## Próximos passos

1. Aguardar agentes de intel/arquitetura concluírem
2. Testar fluxo WhatsApp ponta a ponta
3. Considerar adicionar coluna `role` na tabela `psychologists`
4. `/gsd:discuss-phase 5` — Multi-tenant SaaS

---
*Sessão iniciada 2026-06-01, continuação de session-summary-2026-06-01.md*
