---
updated_at: "2026-06-01T00:00:00Z"
---

# Database Triggers

## Trigger 1: `on_auth_user_created` -> `handle_new_user()`

- **Migration:** `supabase/migrations/00001_initial_schema.sql` (function definition), `00002_create_psychologists.sql` (trigger attachment)
- **Function file:** `supabase/migrations/00001_initial_schema.sql`, lines 33-43
- **Trigger file:** `supabase/migrations/00002_create_psychologists.sql`, lines 30-32
- **Fires:** `AFTER INSERT ON auth.users`
- **Behavior:** Automatically creates a row in `public.psychologists` when a new user signs up via Supabase Auth
- **Original implementation** (00001):
  ```sql
  insert into public.psychologists (id, email, name)
  values (new.id, new.email, coalesce(new.raw_user_meta_data ->> 'name', ''));
  ```
- **Bug discovered:** WhatsApp users have `NULL` email in `auth.users`. The trigger inserts `NULL` into `psychologists.email` which had `NOT NULL` constraint (migration 00002, line 12). This reverts the transaction, GoTrue returns 500, cascade failure.
- **Fix 1 -- Migration 00025** (`supabase/migrations/00025_fix_whatsapp_auth_trigger.sql`):
  - Dropped `NOT NULL` on `public.psychologists.email` (line 12)
  - Updated `handle_new_user()` to use `COALESCE(new.email, '')` (lines 15-29)
- **Fix 2 -- Migration 00026** (`supabase/migrations/00026_fix_handle_new_user_empty_email.sql`):
  - Added `nullif(coalesce(new.email, ''), '')` wrapper (lines 15-29)
  - Reason: empty string `''` passes DB constraint but fails Pydantic `EmailStr` validation downstream (GET /psychologists/me returns 500)
  - This was a 3-layer fix:
    1. DB: trigger stores `NULL` instead of `''` (migration 00026)
    2. Model: `field_validator` in `Psychologist` schema converts `''` -> `None` (`backend/app/models/schemas.py`, lines 150-158)
    3. API: `_sanitize_psychologist_data()` in `psychologists.py` normalizes `''` -> `None` (`backend/app/api/psychologists.py`, lines 23-33)
- **Current implementation** (after 00026):
  ```sql
  insert into public.psychologists (id, email, name)
  values (
    new.id,
    nullif(coalesce(new.email, ''), ''),
    coalesce(new.raw_user_meta_data ->> 'name', '')
  );
  ```

## Trigger 2: `on_psychologists_updated` -> `handle_updated_at()`

- **Migration:** `supabase/migrations/00001_initial_schema.sql` (function definition, lines 19-29), `00002_create_psychologists.sql` (trigger attachment, lines 38-40)
- **Function name:** `public.handle_updated_at()`
- **Fires:** `BEFORE UPDATE ON public.psychologists`
- **Behavior:** Automatically sets `updated_at = now()` on every row modification
- **Implementation:**
  ```sql
  create or replace function public.handle_updated_at()
  returns trigger language plpgsql
  security definer set search_path = ''
  as $$
  begin
    new.updated_at = now();
    return new;
  end;
  $$;
  ```

## Trigger History Summary

| Migration | File | Change |
|-----------|------|--------|
| 00001 | `00001_initial_schema.sql` | Created `handle_new_user()` and `handle_updated_at()` functions |
| 00002 | `00002_create_psychologists.sql` | Attached both triggers. `psychologists.email` is `NOT NULL` |
| 00025 | `00025_fix_whatsapp_auth_trigger.sql` | Dropped `NOT NULL` on email, added `COALESCE` for WhatsApp users |
| 00026 | `00026_fix_handle_new_user_empty_email.sql` | Added `nullif()` to convert empty string to NULL |

## Related RPC

- **Migration 00025 also added:** `public.find_user_by_phone(phone_number text)` RPC (lines 32-38)
- **Purpose:** Enable the backend to find a Supabase Auth user's UUID by phone number without querying `schema("auth")` (which causes PostgREST 406 because the auth schema is not in exposed schemas)
- **Implementation:**
  ```sql
  create or replace function public.find_user_by_phone(phone_number text)
  returns table (user_id uuid)
  language sql
  security definer set search_path = ''
  as $$
    select id from auth.users where phone = phone_number limit 1;
  $$;
  ```
- **Usage:** In `auth_public.py` verify-code flow (`backend/app/api/auth_public.py`, lines 492-494), as fallback when `supabase.auth.admin.create_user()` fails

## Psychologists Table Schema

- **File:** `supabase/migrations/00002_create_psychologists.sql`
- **Columns:** `id` (UUID PK), `email` (unique, nullable after 00025), `name`, `phone`, `crp`, `specialties` (JSONB), `bio`, `avatar_url`, `setup_completed` (boolean), `settings` (JSONB), `subscription` (JSONB), `created_at` (timestamptz), `updated_at` (timestamptz)
- **RLS:** Enabled. SELECT and UPDATE policies both restrict to `id = auth.uid()`
