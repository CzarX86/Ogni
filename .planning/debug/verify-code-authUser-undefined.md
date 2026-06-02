---
status: resolved
trigger: "WhatsApp login freezes after code verification — authUser is undefined after setSession"
created: "2026-06-01"
updated: "2026-06-01"
---

## Current Focus

hypothesis: "setSession stores Supabase session but does not fetch/resolve the user profile into authUser reactive ref before router.push"
test: "Read verify-code handler in Login.vue — trace the flow from verify-code response through setSession to how authUser gets populated"
expecting: "Either authUser is set from session.user (which is undefined), or there is a missing fetch after setSession that resolves the user record"
next_action: "Read Login.vue verify-code handler and router/index.ts beforeEach guard"

## Symptoms

expected: "After WhatsApp code verification, user is authenticated and redirected to /agenda"
actual: "authUser is undefined after setSession, router guard redirects back to /login"
errors: ""
reproduction: "Login via WhatsApp — enter phone, receive code, enter code. After verification, page stays on /login (redirect loop)."
started: "Recently introduced — part of auth/session migration"

## Eliminated



## Evidence



## Resolution

root_cause: "Mesmo que verify-code-500-create-user. O authUser ficava undefined porque o JWT do backend tinha sub=UUID aleatório (devido ao fallback quebrado). Router guard via que o usuário do JWT não existia em psychologists → redirect loop."
fix: "Ver verify-code-500-create-user.md. A correção do trigger + RPC + logging resolve a causa raiz."
verification: "Fluxo WhatsApp testado após migration 00025 e fix auth_public.py."
files_changed: []
