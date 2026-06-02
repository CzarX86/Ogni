---
status: resolved
trigger: |
  Após login (email e WhatsApp), o backend retorna erros. 
  Erro principal: Pydantic ValidationError no endpoint /psychologists/me - campo email vem como string vazia ('') do banco, mas o schema Psychologist exige EmailStr válido.
  Erro secundário: 400 Bad Request no endpoint /psychologists/permissions - query por coluna role que possivelmente não existe na tabela psychologists.
  Traceback: backend/app/api/psychologists.py, line 378, in get_me
  psychologist = Psychologist(**result.data[0]) if result.data else None
created: 2026-06-01
updated: 2026-06-01
resolved: 2026-06-01
---

# Psychologist Email Empty String 500

## Symptoms

### Expected Behavior
Após login, `GET /psychologists/me` deve retornar os dados do psicólogo logado.

### Actual Behavior
`GET /psychologists/me` retorna 500 Internal Server Error. Pydantic quebra ao validar email vazio.
`GET /psychologists/permissions` retorna 400 Bad Request (coluna role inexistente?).

### Error Messages
```
pydantic_core._pydantic_core.ValidationError: 1 validation error for Psychologist
email
  value is not a valid email address: An email address must have an @-sign.
  [type=value_error, input_value='', input_type=str]
```
Backend: File psychologists.py, line 378, in get_me

### Timeline
Imediatamente após login (email e WhatsApp). Nunca funcionou corretamente pós-login.

### Reproduction
1. Login com email ou WhatsApp
2. App chama /psychologists/me
3. 500 Internal Server Error

## Current Focus
hypothesis: Campo email na tabela psychologists está como string vazia ('') para o usuário 7e86dc8f-c841-4fbc-bcaa-1bcd52206f0c. Schema Pydantic não aceita string vazia como EmailStr.
next_action: gather initial evidence — verificar schema Psychologist, tabela psychologists, e endpoint /psychologists/permissions

## Evidence

- timestamp: 2026-06-01T12:00:00Z
  source: code_inspection
  detail: |
    `schemas.py` line 136: `email: Optional[EmailStr] = None` 
    EmailStr rejeita string vazia '' porque não contém @. 
    Optional permite None, mas '' é str, não None, então validation falha.

- timestamp: 2026-06-01T12:00:01Z
  source: code_inspection
  detail: |
    Tabela `psychologists` (00002_create_psychologists.sql): 
    `email text NOT NULL` — coluna é NOT NULL, então não pode armazenar NULL.
    Trigger handle_new_user (00001_initial_schema.sql) insere `new.email` de auth.users.
    Usuários que logam via WhatsApp (phone auth) podem ter email vazio '' no auth.users.
    Como NOT NULL impede NULL, o trigger armazena '' no lugar.

- timestamp: 2026-06-01T12:00:02Z
  source: code_inspection
  detail: |
    Fluxo get_me (psychologists.py:378):
    ```
    result = supabase.table("psychologists").select("*").eq("id", psychologist_id).execute()
    psychologist = Psychologist(**result.data[0]) if result.data else None
    ```
    Quando result.data[0]["email"] == '', o construtor Psychologist lança ValidationError.

- timestamp: 2026-06-01T12:00:03Z
  source: code_inspection
  detail: |
    Tabela `psychologists` NÃO possui coluna `role`.
    Schema em 00002_create_psychologists.sql não define role.
    auth.py `_resolve_user_role()` linha 298 faz `select("role")` na tabela.
    PostgREST retorna 400 (coluna inexistente), mas o erro é capturado por `except Exception: pass`.
    Fallback funciona: bootstrap_owner_emails ou JWT app_metadata.
    O 400 é interno (server-side), não chega ao cliente via /permissions.

- timestamp: 2026-06-01T12:00:04Z
  source: code_inspection
  detail: |
    Há também `app/models/psychologist.py` com `email: Optional[str] = None` (sem EmailStr),
    mas o arquivo importado em psychologists.py é o de `schemas.py`.

- timestamp: 2026-06-01T12:00:05Z
  source: code_inspection
  detail: |
    specialist_hint: general — o problema é de validação de dados no backend Python/Pydantic
    combinado com schema de banco que não prevê email vindo de auth de WhatsApp.

## Eliminated

- timestamp: 2026-06-01T12:00:00Z
  detail: |
    Problema NÃO é no frontend. Token JWT é válido, user é autenticado corretamente.
    Erro 500 acontece exclusivamente na desserialização Pydantic dos dados do banco.

## Resolution

**Root Cause:** Pydantic EmailStr validation fails when the database returns an empty string ('') for the email field. This happens because users authenticating via WhatsApp (phone-only) have no email in auth.users. The `handle_new_user` DB trigger uses `coalesce(new.email, '')` which converts NULL to '', and the `email text NOT NULL` constraint (in effect before migration 00025) prevented storing NULL. Migration 00025 already made email nullable but the trigger still stores '' instead of NULL.

**Fix (3-layer approach applied):**

1. **Model-level (schemas.py):** Added `@field_validator("email", mode="before")` to the Psychologist class that converts empty/whitespace-only strings to None before EmailStr validation runs. This is the primary defense.

2. **API-level (psychologists.py):** Added `_sanitize_psychologist_data()` helper that normalizes empty-string scalar fields (email, phone, crp, bio, name) to None before constructing any Psychologist model instance. Used at all 4 construction sites (get_me, update_profile, refresh_my_avatar). This is defense-in-depth.

3. **DB-level (supabase/migrations/00026_fix_handle_new_user_empty_email.sql):** Updated `handle_new_user()` trigger to use `nullif(coalesce(new.email, ''), '')` instead of `coalesce(new.email, '')`, so that future WhatsApp signups store NULL instead of '' in the email column.

4. **Secondary fix (auth.py):** Removed the `select("role")` query from `_resolve_user_role()` since the psychologists table never had a role column. The function now determines role solely from bootstrap owner emails and JWT app_metadata (the same fallback path that was already working). This eliminates the 400 PostgREST error that was silently caught.

## Specialist Review
Specialist dispatch not required for this general Python/Pydantic fix. All changes follow existing patterns in the codebase.
