---
title: "Fix WhatsApp OTP — inject token into Supabase session"
date: 2026-05-30
priority: high
---

# Fix WhatsApp OTP → Supabase Session

## Problem

`Login.vue` calls `POST /auth/whatsapp/verify-code`, receives `access_token` (custom JWT), but never calls `supabase.auth.setSession()` or stores the token in Supabase's session store. The router guard (`router/index.ts`) checks `authUser.value` which only updates via `supabase.auth.onAuthStateChange`. Result: WhatsApp login appears to succeed but the user is not actually authenticated.

## Root cause

`_create_supabase_token` in `auth_public.py` generates a custom JWT (HS256, 24h TTL) instead of using Supabase Auth's native session. The frontend receives it and calls `router.push('/dashboard')` without:

1. Setting the token in Supabase's session via `supabase.auth.setSession()`
2. Storing the token in localStorage for `api.ts` interceptor

## Fix

In `Login.vue` → `verifyWhatsappCode()` after successful response:

```typescript
// Set the token in Supabase's session
const { access_token } = res
if (access_token) {
  await supabase.auth.setSession({
    access_token,
    refresh_token: '', // custom JWT has no refresh
  })
}
```

Also verify `api.ts` interceptor reads from `supabase.auth.getSession()` for the Authorization header.

## Owner/God user setup

OWNER_EMAILS_CSV already includes `julio.cezar777@gmail.com`. To activate:
1. Create Supabase Auth user with that email (or login via email/password)
2. Role `owner` is auto-assigned by `get_roles_for_user()` in `auth.py`
3. Owner has unrestricted tenant access + admin routes

## Acceptance criteria

- [ ] WhatsApp OTP login → user authenticated in Supabase
- [ ] WhatsApp OTP signup → new user created + authenticated
- [ ] Router guard passes after WhatsApp login
- [ ] API calls include Bearer token after WhatsApp login
- [ ] Owner email login → `is_owner` returns true
