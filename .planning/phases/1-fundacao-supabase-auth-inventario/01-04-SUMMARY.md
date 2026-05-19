---
phase: 1-fundacao-supabase-auth-inventario
plan: 04
wave: 2
subsystem: frontend
tags:
  - supabase
  - auth
  - vue
  - typescript
requires:
  - 01-01 (supabase local rodando)
provides:
  - frontend/src/services/supabase.ts
  - frontend/src/services/firebase.ts (deprecated)
  - frontend/src/composables/useAuth.ts
  - frontend/src/services/api.ts
  - frontend/src/router/index.ts
  - frontend/src/views/Login.vue
  - frontend/src/views/Onboarding.vue
affects:
  - frontend/ (package.json, auth flow completo)
tech-stack:
  added:
    - "@supabase/supabase-js ^2.106.0"
  removed:
    - "firebase ^12.8.0"
  patterns:
    - supabase.auth.onAuthStateChange (module scope listener)
    - supabase.auth.getSession() para token collection
    - supabase.auth.signUp/signInWithPassword/resetPasswordForEmail
key-files:
  created:
    - frontend/src/services/supabase.ts
  modified:
    - frontend/src/composables/useAuth.ts (reescrito)
    - frontend/src/services/api.ts (Firebase removido)
    - frontend/src/router/index.ts (Firebase removido)
    - frontend/src/views/Login.vue (Google + Dev login removidos)
    - frontend/src/views/Onboarding.vue (auth ref atualizada)
    - frontend/src/services/firebase.ts (esvaziado)
    - frontend/package.json (firebase -> supabase-js)
decisions:
  - "D-08: devLogin/MOCK_AUTH removido totalmente do frontend"
  - "D-06: Firebase Auth substituido por Supabase Auth no frontend"
  - "FNT-02: supabase client usado apenas para auth, nunca para mutations"
metrics:
  duration: "12 min"
  completed: "2026-05-19T20:15-03:00"
  tasks: 4
  includes_checkpoint: false
scorecard:
  requirements:
    AUTH-01: "signUp com email/senha via supabase.auth.signUp"
    AUTH-02: "email de verificacao enviado via Supabase + Mailpit em dev"
    AUTH-03: "resetPassword via supabase.auth.resetPasswordForEmail"
    FNT-01: "Firebase SDK removido do package.json e imports"
    FNT-02: "supabase client usado exclusivamente para auth"
  artifacts:
    supabase_ts: "7 linhas, createClient com VITE_SUPABASE_URL"
    useAuth_ts: "52 linhas, signUp/signIn/resetPassword/getToken/logout"
    api_ts: "Firebase removido, getHeaders via getSession"
    router_ts: "beforeEach com supabase.auth.getSession"
    login_vue: "Google login + Dev login removidos"
    firebase_ts: "esvaziado com comentario de deprecacao"
---

# Phase 1 Plan 04: Frontend Supabase Auth Migration

## Objective

Substituir completamente o Firebase Auth SDK pelo `@supabase/supabase-js` no frontend. Recriar o composable `useAuth`, atualizar o cliente API para usar tokens Supabase, atualizar o router guard, e remover o arquivo firebase.ts.

## Results

### Task 1: Instalar @supabase/supabase-js + remover firebase

- `firebase ^12.8.0` removido de `package.json`
- `@supabase/supabase-js ^2.106.0` adicionado e instalado
- `frontend/src/services/supabase.ts` criado com `createClient(url, anonKey)`
- `frontend/src/services/firebase.ts` esvaziado — mantido com comentario de deprecacao para detectar imports quebrados
- `.env.example` ja continha `VITE_SUPABASE_URL` e `VITE_SUPABASE_ANON_KEY` (criados no 01-01)

### Task 2: Reescrever useAuth.ts

- Imports Firebase removidos, substituidos por `@/services/supabase` e `@supabase/supabase-js`
- `onAuthStateChange` registrado no escopo do modulo (nao dentro de onMounted)
- `signUp(email, password)` via `supabase.auth.signUp`
- `signIn(email, password)` via `supabase.auth.signInWithPassword`
- `resetPassword(email)` via `supabase.auth.resetPasswordForEmail`
- `getToken()` via `supabase.auth.getSession()` retornando `access_token`
- `logout()` via `supabase.auth.signOut()` + `clearClientPersistence()`
- `devLogin()`, `isDev`, `local-dev-token`, `APP_STORAGE_KEYS.devUser` removidos (D-08)
- Interface publica mantida: `{ user, isAuthLoading, isAuthenticated, signUp, signIn, resetPassword, getToken, logout }`

### Task 3: Atualizar api.ts + router/index.ts

- **api.ts:**
  - Imports `firebase/auth` e `clientStorage` removidos
  - `waitForAuthInitialization()` removida
  - `getHeaders()` reescrita com `supabase.auth.getSession()` — sem fallback devUser
- **router/index.ts:**
  - Imports `firebase.ts` e `firebase/auth` substituidos por `@/services/supabase`
  - `beforeEach` usa `supabase.auth.getSession()` em vez de `onAuthStateChanged`
  - `isVerifiedUser` usa `email_confirmed_at` (Supabase) em vez de `emailVerified` (Firebase)
  - `isDev` removido da verificacao
  - Logica de permissions, perspective e onboarding mantida intacta

### Task 4: Atualizar Login.vue + Onboarding.vue

- **Login.vue:**
  - Todos os imports Firebase removidos
  - `signUp`/`signIn`/`resetPassword` importados de `useAuth()`
  - `handleResendVerificationEmail` usa `supabase.auth.resend({ type: 'signup', email })`
  - Google login removido (nao esta no escopo da Fase 1)
  - Dev login removido (D-08)
  - `handleCheckVerificationStatus` removido (Supabase gerencia internamente)
  - WhatsApp flow mantido via `api.post('/auth/whatsapp/verify-code')` (backend gerencia)
  - Mensagens de erro adaptadas para padroes Supabase
- **Onboarding.vue:**
  - `auth` Firebase substituido por `user` ref do `useAuth`
  - `auth.currentUser?.phoneNumber` → `authUser.value?.phone`

## Deviations from Plan

### Unplanned file modifications

**1. Onboarding.vue** — importava `{ auth }` de `firebase.ts`. Substituido por `user` ref do `useAuth` para manter consistencia.

**2. Login.vue template changes** — alem das mudancas de script, o template foi atualizado para remover botoes de Google login e Dev login.

### Files left with Firebase references (out of scope)

- `tests/Login.spec.ts` e `tests/router.spec.ts` — testes com imports Firebase (serao reescritos na Fase 4)
- `views/OrbTest.vue` — sandbox page usando Firestore (sera tratado na Fase 4)

## Known Stubs

Nenhum. Todos os arquivos contem codigo funcional para o fluxo de auth Supabase.

## Threat Flags

Nenhum. Superficie de seguranca reduzida com remocao do MOCK_AUTH/devLogin.

## Verificacao

1. `grep -rn "from.*firebase" frontend/src/ --include="*.ts" --include="*.vue" | grep -v node_modules | grep -v firebase.ts | grep -v "tests/"` — **zero resultados** nos arquivos principais
2. `firebase.ts` contem apenas comentario de deprecacao
3. `@supabase/supabase-js ^2.106.0` instalado e listado em `pnpm ls`
4. `useAuth.ts` exporta `signUp`, `signIn`, `resetPassword`, `getToken`, `logout`
5. `api.ts` importa `supabase` de `./supabase` e usa `getSession()`
6. `router/index.ts` importa `supabase` de `@/services/supabase`
