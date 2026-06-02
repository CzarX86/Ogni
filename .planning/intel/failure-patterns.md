---
updated_at: "2026-06-01T00:00:00Z"
---

# Known Failure Patterns

This document catalogs failure patterns discovered during debug sessions, with exact file paths and line numbers.

## 1. Silent `except Exception:` Blocks

These swallow errors without logging, making production debugging extremely difficult.

### 1a. `_fetch_jwks_public_key()` -- silent pass

- **File:** `backend/app/services/auth.py`, line 125-126
- **Code:** `except Exception: pass`
- **Effect:** If JWKS fetch or key parsing fails (network error, malformed JWKS response, unsupported curve), the exception is silently discarded. The function returns `None`, and the caller falls through to HS256 fallback or fails with a generic "JWT verification keys not available" message
- **Root cause location:** Lines 78-127, the entire JWKS fetch and EC/RSA key reconstruction is inside a bare `try/except Exception: pass`

### 1b. `_decode_jwt_header()` -- silent return empty

- **File:** `backend/app/services/auth.py`, line 54-55
- **Code:** `except Exception: return {}`
- **Effect:** If JWT header base64 decoding fails for any reason, returns empty dict. The caller then defaults to HS256 algorithm, which may produce confusing "JWT secret not configured" errors if the token was actually malformed

### 1c. Captcha verification -- silent swallow

- **File:** `backend/app/api/auth_public.py`, lines 118-119
- **Code:** `except Exception: raise HTTPException(status_code=503, detail="Falha ao validar captcha.")`
- **Effect:** If the captcha verification HTTP request fails, the actual error is lost. Only a generic "Falha ao validar captcha" message is returned. The original exception (network timeout, DNS failure, TLS error) is never logged

### 1d. Delivery status update -- silent pass

- **File:** `backend/app/api/auth_public.py`, lines 381-382
- **Code:**
  ```python
  except Exception:
      pass
  ```
- **Effect:** If updating the `auth_phone_otps` delivery status to "failed" fails, the error is silently ignored. Since this is inside the error path of OTP sending, the main HTTPException was already raised, so this is a secondary failure in status tracking

### 1e. Auth OTP query -- silent pass in error path

- **File:** `backend/app/api/auth_public.py`, lines 381-382 (same block)
- This is the same `except Exception: pass` inside the OTP delivery failure handler. The `supabase.table(...).update(...).eq(...).execute()` call is wrapped but any failure there is silently ignored

## 2. `schema("auth")` PostgREST 406 Errors

- **Evidence:** Comment in `backend/app/api/auth_public.py`, line 491: `# Recover UUID via RPC (schema("auth") is not exposed in PostgREST -> 406)`
- **Root cause:** The `auth` schema is not exposed in PostgREST's `db_schemas` configuration. Any query like `supabase.from_("users", schema="auth").select(...)` returns HTTP 406
- **Mitigation:** Migration 00025 added `find_user_by_phone()` RPC (`supabase/migrations/00025_fix_whatsapp_auth_trigger.sql`, lines 32-38), which uses `security definer` to query `auth.users` directly

## 3. UUID Mismatch Between Auth and Psychologist

- **Location:** `backend/app/api/auth_public.py`, lines 489-500
- **Problem:**
  1. `supabase.auth.admin.create_user(phone=...)` is called
  2. If it fails (e.g., user already exists in DB but not in auth_phone_identities), the exception is caught
  3. `find_user_by_phone()` RPC tries to recover the UUID
  4. If BOTH fail, a random UUID is generated: `uid = str(uuid.uuid4())` (line 500)
  5. This random UUID does NOT match any `auth.users.id` or `psychologists.id`
  6. The custom JWT generated with this UUID will never match any real user
  7. When this user tries to make authenticated requests, the JWT `sub` claim won't match any psychologist record -- causing 403/404 on any data access
- **Recommendation:** The `uid = str(uuid.uuid4())` fallback should be removed or at minimum logged at ERROR level instead of WARNING

## 4. Pydantic EmailStr Rejects Empty String from DB

- **Bug:** WhatsApp users have `NULL` email in `auth.users`. The `handle_new_user()` trigger originally inserted `NULL` into `psychologists.email` (violated `NOT NULL`). Migration 00025 fixed this by using `COALESCE(new.email, '')`, but empty string `''` fails Pydantic's `EmailStr` validation
- **Error:** Requesting `GET /psychologists/me` returns HTTP 500 with `EmailStr` validation error
- **3-layer fix:**
  1. **DB** (`supabase/migrations/00026_fix_handle_new_user_empty_email.sql`): `nullif(coalesce(new.email, ''), '')` in trigger stores NULL instead of ''
  2. **Model** (`backend/app/models/schemas.py`, lines 150-158):
     ```python
     @field_validator("email", mode="before")
     @classmethod
     def normalize_email(cls, v: Optional[str]) -> Optional[str]:
         if v is None:
             return v
         stripped = v.strip()
         if not stripped:
             return None
         return stripped
     ```
  3. **API** (`backend/app/api/psychologists.py`, lines 23-33):
     ```python
     def _sanitize_psychologist_data(data: Dict[str, Any]) -> Dict[str, Any]:
         sanitized = dict(data)
         for key in ("email", "phone", "crp", "bio", "name"):
             value = sanitized.get(key)
             if isinstance(value, str) and not value.strip():
                 sanitized[key] = None
         return sanitized
     ```

## 5. Supabase DB Reset Wipes All Users

- **Issue:** Running `supabase db reset` drops all data including `auth.users`. The `handle_new_user()` trigger only fires on INSERT into `auth.users`, which only happens through Supabase Auth signup. After a reset, there is no easy way to recreate the dev user
- **Recovery script:** `scripts/create_dev_user.py`
  - Recreates the owner user (`julio.cezar777@gmail.com`) via `supabase.auth.admin.create_user()`
  - Verifies the `handle_new_user()` trigger created the psychologist record
  - Falls back to manual INSERT if trigger did not fire
  - Verifies role resolution

## 6. WhatsApp Dual-Instance Complexity

- **Auth instance** (`AUTH_WHATSAPP_INSTANCE_NAME` in env): Used only for OTP code delivery during login (`backend/app/api/auth_public.py`, line 262)
- **Tenant instance** (`WHATSAPP_INSTANCE_NAME` or `tenant_{psychologist_id}`): Used for patient communication (`backend/app/main.py`, line 155: `"instance_name": f"tenant_{apt['psychologist_id']}"`)
- **Failure risk:** If the auth instance is disconnected (QR expired, WhatsApp outage), no users can log in via WhatsApp OTP. If a tenant instance is disconnected, that psychologist cannot send messages to patients
- **Instance health:** Checked via `GET /instance/connectionState/{instance_name}` on Evolution API (`backend/app/services/whatsapp_service.py`, line 116-118)

## 7. Email-Empty WhatsApp Users in OTP Verify

- **Location:** `backend/app/api/auth_public.py`, lines 482-488
- **Issue:** When creating a Supabase Auth user via `admin.create_user(phone=...)`, no email is set. The `handle_new_user()` trigger (post-fix) stores `NULL` in `psychologists.email` via `nullif(coalesce(...))`. This is correct now, but any code path that assumes `email` is non-NULL will break
- **Affected endpoints:** Any endpoint using `Psychologist` Pydantic model with `EmailStr` email field (which is `Optional[EmailStr]` now, so validated with the field_validator above)

## 8. Missing Role Column in Psychologists Table

- **Current architecture:** `_resolve_user_role()` (`backend/app/services/auth.py`, lines 288-300) resolves roles ONLY from bootstrap owner emails and JWT `app_metadata`. There is NO database-backed role column in the `psychologists` table
- **Implication:** Changing a user's role requires updating JWT custom claims (via Supabase Auth admin API) or modifying the `OWNER_EMAILS_CSV` env var. There is no `psychologists.role` column to query, despite what the task description suggests
- **Verification:** `supabase/migrations/00002_create_psychologists.sql` defines the table schema with no `role` column. No later migration adds one
