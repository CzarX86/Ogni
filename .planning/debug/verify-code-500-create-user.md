---
slug: verify-code-500-create-user
status: resolved
trigger: "[Debug] WhatsApp login — backend 500 ao criar usuário no Supabase Auth"
created: 2026-06-01
updated: 2026-06-01
---

## Current Focus

Diagóstico completo. Nenhuma ação pendente.

## Symptoms (do log)

```
POST http://localhost:54321/auth/v1/admin/users "HTTP/1.1 500 Internal Server Error"
GET  http://localhost:54321/rest/v1/users?select=id&phone=eq.%2B5511998102806 "HTTP/1.1 406 Not Acceptable"
```

- Fluxo: /auth/whatsapp/verify-code → `supabase.auth.admin.create_user()` → 500 → fallback `schema("auth").table("users")` → 406 → uid aleatório → frontend redirect loop

## Root Cause (3 camadas encadeadas)

### Camada 1 — Trigger em auth.users causa 500 no create_user

**Arquivo:** `supabase/migrations/00002_create_psychologists.sql:30-32`

```sql
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();
```

**Trigger function:** `supabase/migrations/00001_initial_schema.sql:33-43`

```sql
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = ''
as $$
begin
  insert into public.psychologists (id, email, name)
  values (new.id, new.email, coalesce(new.raw_user_meta_data ->> 'name', ''));
  return new;
end;
$$;
```

**Problema:** O trigger faz `insert into public.psychologists (id, email, name) values (new.id, new.email, ...)`. Quando o usuário é criado via WhatsApp (phone only, sem email), `new.email` é NULL. A coluna `public.psychologists.email` tem `NOT NULL`:

**Arquivo:** `supabase/migrations/00002_create_psychologists.sql:12`

```sql
email text unique not null,
```

**Cadeia:**
1. Backend chama `supabase.auth.admin.create_user({"phone": phone_e164, "phone_confirm": True, ...})` → POST para `/auth/v1/admin/users`
2. GoTrue cria registro em `auth.users` com `email = NULL, phone = phone_e164`
3. Trigger `on_auth_user_created` (AFTER INSERT) dispara
4. `handle_new_user()` tenta INSERT em `public.psychologists` com `email = NULL`
5. Violação de `NOT NULL` → trigger lança exceção
6. Transação do `auth.users` insert é revertida (ROLLBACK)
7. GoTrue retorna 500 Internal Server Error para o backend

### Camada 2 — Fallback schema("auth") falha com 406

**Arquivo:** `backend/app/api/auth_public.py:481-483`

```python
auth_users = supabase.schema("auth").table("users").select("id").eq("phone", phone_e164).execute()
```

**Problema:** O `schema("auth")` do supabase-py envia uma requisição ao PostgREST com header `Accept-Profile: auth`. O schema `auth` NÃO está exposto no PostgREST:

**Arquivo:** `supabase/config.toml:13`

```toml
[api]
schemas = ["public", "graphql_public"]
```

O PostgREST retorna 406 Not Acceptable porque `auth` não está na lista de schemas expostos. O except interno captura a exceção, `uid` fica `None`, e o código cai para `uid = str(uuid.uuid4())` (linha 487).

### Camada 3 — UUID aleatório quebra chain de autenticação

Quando o fallback gera um UUID aleatório:
- JWT tem `sub: {uuid-aleatorio}`
- Esse UUID não existe em `auth.users` nem em `public.psychologists`
- Frontend tenta usar o JWT, mas o guard de rota não encontra psychologist com esse ID
- `authUser` fica undefined → redirect loop

### Resumo da cascata

```
create_user() → trigger → NOT NULL email → 500
  → fallback schema("auth") → schema não exposto → 406
    → uid aleatório → JWT inválido → redirect loop
```

## Evidence

- timestamp: 2026-06-01
  checked: backend/app/api/auth_public.py:393-510
  found: verify_whatsapp_code handler — linha 472 chama create_user com phone only (sem email). Linha 482 tenta schema("auth") como fallback.
  implication: O código tenta criar usuário sem email, o que aciona o trigger problemático.

- timestamp: 2026-06-01
  checked: supabase/migrations/00002_create_psychologists.sql:12,30-32
  found: trigger on_auth_user_created roda handle_new_user() que tenta INSERT com new.email na tabela public.psychologists que tem email NOT NULL.
  implication: Usuários sem email (WhatsApp) sempre quebram o trigger.

- timestamp: 2026-06-01
  checked: supabase/migrations/00001_initial_schema.sql:33-43
  found: handle_new_user() function — usa new.email sem coalesce ou fallback.
  implication: Se new.email é NULL, a função falha.

- timestamp: 2026-06-01
  checked: supabase/config.toml:13
  found: schemas = ["public", "graphql_public"] — auth NÃO está incluído.
  implication: supabase.schema("auth").table("users") via PostgREST sempre retorna 406.

- timestamp: 2026-06-01
  checked: backend/app/services/supabase.py:23-24
  found: Cliente supabase usa SUPABASE_SERVICE_ROLE_KEY, que tem permissão para chamar admin API.
  implication: O problema não é falta de permissão — é o trigger no banco.

- timestamp: 2026-06-01
  checked: Via código — supabase-py 2.30.0, auth.admin.create_user() chama POST /auth/v1/admin/users com headers apiKey + Authorization = service_role_key
  found: A chamada admin API está correta do ponto de vista do cliente.
  implication: O 500 vem exclusivamente do servidor GoTrue ao executar o INSERT + trigger.

- timestamp: 2026-06-01
  checked: pip freeze — supabase==2.30.0
  found: Versão atual do supabase-py.
  implication: schema("auth") envia Accept-Profile: auth header, que exige schema exposto.

## Eliminated

- Permissão do service_role_key: O 500 não é 401/403, é 500. A chave chega ao servidor.
- Falta de coluna phone em auth.users: Local Supabase GoTrue suporta phone desde versões recentes (o request chega ao servidor, o trigger que falha).
- Erro de rede/connectivity: O POST retorna resposta HTTP 500, não timeout.
- Bug no supabase-py: create_user() faz a chamada corretamente com headers adequados.

## Resolution

root_cause: "Trigger on_auth_user_created em auth.users tenta INSERT em public.psychologists com email=NULL (usuário criado via phone only), violando NOT NULL constraint. A transação de criação do usuário é revertida, GoTrue retorna 500. O fallback com schema('auth') também falha (406) porque o schema auth não está exposto no PostgREST."
fix: "Migration 00025: DROP NOT NULL em psychologists.email + COALESCE no handle_new_user() + find_user_by_phone() RPC. Backend auth_public.py: fallback trocado de schema('auth') por supabase.rpc('find_user_by_phone') + logging nos except blocks. Script scripts/create_dev_user.py para recriar owner após db reset."
verification: "create_dev_user.py executado com sucesso — usuário criado, trigger funcionou, role owner resolvida."
files_changed: ["supabase/migrations/00025_fix_whatsapp_auth_trigger.sql", "backend/app/api/auth_public.py:480-491", "scripts/create_dev_user.py"]

---

## Fix directions (diagnose only — não aplicar)

### Correção primária: Trigger handle_new_user() deve aceitar email NULL

Modificar a função `handle_new_user()` em `00001_initial_schema.sql` para usar `COALESCE`:

```sql
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = ''
as $$
begin
  insert into public.psychologists (id, email, name)
  values (
    new.id,
    coalesce(new.email, ''),  -- ou um placeholder como 'whatsapp-' || new.id
    coalesce(new.raw_user_meta_data ->> 'name', '')
  );
  return new;
end;
$$;
```

Ou tornar `public.psychologists.email` nullable (mas isso tem implicações em outras partes do sistema que assumem email não-nulo).

### Correção secundária: Fallback não deve depender de PostgREST

Em vez de `supabase.schema("auth").table("users")`, o fallback deve usar uma chamada direta ao banco via `supabase.rpc()` ou uma query SQL direta com o client do banco. Alternativa: chamar `supabase.auth.admin.get_user_by_id(uid_tentativo)` ou listar usuários.

Melhor ainda: o código do except deveria **logar o erro real** para debug, em vez de silenciar com `except Exception: pass`.

### Observação sobre o resolved anterior

O arquivo `.planning/debug/verify-code-500-create-user.md` (versão anterior, status: resolved) documentou a substituição do segundo `create_user` por `schema("auth").table("users")`. Essa correção mitigou o problema de double-call mas não resolveu o 500 original, porque:
1. O 500 original (trigger) nunca foi corrigido
2. O fallback via `schema("auth")` não funciona com a config local (schema não exposto)
3. O código ainda gera UUID aleatório no pior caso
