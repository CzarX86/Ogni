---
slug: fix-regressions-auth-unified
title: Corrigir regressões pós-reset + Auth unificado WhatsApp/Email
status: resolved
created: 2026-06-02
updated: 2026-06-02
---

# Thread: Corrigir regressões pós-reset + Auth unificado WhatsApp/Email

## Goal

Corrigir perda de dados após `supabase db reset` (role, settings, CORS/500) e implementar auth unificado com single UID para email e WhatsApp.

## Context

Após `supabase db reset`, múltiplos problemas: role "owner" perdido, settings zerados, erros 500/CORS. Causa raiz: migration de role ausente, script de recovery incompleto, CORS frágil.

Plano completo em: `/Users/juliocezar/.claude/plans/quero-que-fa-a-um-wobbly-kitten.md`

## Progresso

### Concluído (17/17)

- **Passo 1:** Migration `00028_add_role_to_psychologists.sql` — coluna role + handle_new_user atualizado + is_owner()
- **Passo 2:** `_resolve_user_role` cascade DB-first (DB → bootstrap emails → JWT app_metadata)
- **Passo 3:** Validação de env vars no startup (`_validate_critical_env_vars` em main.py)
- **Passo 4:** CORS dev regex com `localhost` para qualquer porta
- **Passo 5:** Redirect URLs no `supabase/config.toml`
- **Passo 6:** `scripts/create_dev_user.py` — idempotente, seta role, backup/restore settings
- **Passo 7:** `supabase/seed.sql` — removidos inserts hardcoded, documentado seed_dev_users.py
- **Passo 8:** `scripts/seed_dev_users.py` — cria usuários de teste via Admin API
- **Passo 9:** `backend/.env.example` — instruções de obtenção de valores
- **Passo 10:** `package.json` — scripts dev:kill, dev:setup, prefixados no dev/dev:full
- **Passo 11:** `CLAUDE.md` — documentado recovery pós-reset
- **Passo 12:** `POST /auth/register` — endpoint unificado de cadastro (email+phone+name, password opcional)
- **Passo 13:** Identity linking no `verify-code` — lookup phone identity, usa UID vinculado, feature flag legacy
- **Passo 14:** Phone sync no JWT (`_resolve_phone_fallback` usa `phone` e `phone_number`) e sync reverso no `/profile`
- **Passo 15:** `GET /auth/check-availability` — validação client-side de email e phone
- **Passo 16:** `Login.vue` — formulário unificado com toggle de password, debounce check-availability, OTP pós-register
- **Passo 17:** Migration `00029_consolidate_phone_identities.sql` — unique constraint + indexes

## Next Steps

1. ~~Commit dos passos 1-5~~ ✓
2. ~~Continuar passos 6-11 (scripts e DX)~~ ✓
3. ~~Implementar Grupo D (auth unificado)~~ ✓
4. ~~Verificação completa~~ ✓ (parcial — ver abaixo)

## Verificação

### OK
- `supabase db reset` — 30 migrations aplicadas sem erro
- `create_dev_user.py` — idempotente, role=owner, resolve corretamente
- `seed_dev_users.py` — 2 psicólogas de teste criadas
- Backend sobe sem `SystemExit` — env vars validadas
- `POST /auth/register` — endpoint responde, detecta email duplicado (409)
- `GET /auth/check-availability` — endpoint existe e responde
- Kong restart necessário pós-reset (cache DNS)

### Issue conhecido
- `list_users()` sync em endpoint async causa 503 intermitente (pré-existente, não relacionado às mudanças)
- MOCK_AUTH UID mismatch com usuário real (pré-existente)
- Chaves ANON/SERVICE_ROLE mudam pós-reset — `.env` precisa ser atualizado com `supabase status -o env`

## References

- Plano detalhado: `/Users/juliocezar/.claude/plans/quero-que-fa-a-um-wobbly-kitten.md`
- Branch: `gsd/v1.0-milestone`
- Migration role: `supabase/migrations/00028_add_role_to_psychologists.sql`
- Auth service: `backend/app/services/auth.py`
- Main config: `backend/app/main.py`
