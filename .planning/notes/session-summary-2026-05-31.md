---
title: "Session summary — Auth & WhatsApp improvements"
date: 2026-05-31
context: "/gsd:explore → implementação dos todos #2, #1. Interrompido para limpeza de contexto."
---

# Session Summary: Auth & WhatsApp Improvements

## Origem

`/gsd:explore` sobre melhorar experiência de cadastro e login. Prioridades definidas:
1. Arrumar WhatsApp auth (token não injetado no Supabase session)
2. Acesso God/owner (dono do sistema)
3. Melhorar UX geral do login
4. Google OAuth (não priorizado)

## Artefatos criados

| Arquivo | Tipo | Descrição |
|---------|------|-----------|
| `.planning/notes/whatsapp-dual-instance-architecture.md` | Note | Arquitetura dual-instance (auth vs tenant) |
| `.planning/todos/pending/fix-whatsapp-otp-supabase-session.md` | Todo #1 | Bug crítico: token OTP não injetado |
| `.planning/todos/pending/re-enable-admin-whatsapp-integrations.md` | Todo #2 | Reabilitar admin WhatsApp |
| `.planning/todos/pending/create-whatsapp-webhook-live-feed.md` | Todo #3 | Webhook live feed (novo) |

## Limpeza de todos obsoletos

Movidos para `completed/`:
- `modular-cleanup-v1.md`
- `firestore-postgresql-inventory.md`

Mantido (usuário não tinha certeza):
- `setup-supabase-auth.md`

## TODO #2 — DONE: Reabilitar admin WhatsApp auth-instance + AdminIntegrations

### Alterações realizadas

**Backend — `backend/app/main.py`:**
- Linha 49: descomentado `from app.api.admin import router as admin_router`
- Linha 261: descomentado `app.include_router(admin_router)`
- O admin.py monolítico contém APENAS 3 rotas WhatsApp auth-instance:
  - `GET /admin/whatsapp/auth-instance/status`
  - `POST /admin/whatsapp/auth-instance/connect`
  - `POST /admin/whatsapp/auth-instance/disconnect`
- Sub-routers admin permanecem comentados (não necessários)
- Verificado: backend importa limpo, 3 rotas ativas
- O endpoint `/admin/system-health` já estava ativo direto no `app` (linha 330), sem conflito

**Frontend — `frontend/src/router/index.ts`:**
- Linha 23: adicionado `const AdminIntegrations = () => import('../views/AdminIntegrations.vue')`
- Linhas 113-118: adicionada rota `/admin/integrations` → `AdminIntegrations` com `meta: { requiresAuth: true }`
- NÃO reabilitado AdminDashboard (monólito com 5 seções, dependências quebradas em módulos dormentes)
- AdminIntegrations é standalone — tem seu próprio fetchData, onMounted, sem dependência do shell

**Frontend — `frontend/src/config/perspectiveAccess.ts`:**
- Linha 10: adicionado `/^\/admin\/integrations$/` à whitelist de rotas owner
- Sem isso o router guard redirecionava pra `/agenda`

**Frontend — `frontend/src/components/layout/Navbar.vue`:**
- Linha 29: adicionado `MessageSquare` aos imports do lucide-vue-next
- Linha 190: adicionado `{ label: 'Integrações', icon: MessageSquare, path: '/admin/integrations' }` ao menu owner

**Verificações:**
- Backend: `python -c "from app.api.admin import router"` → OK, 3 rotas
- Frontend: `vue-tsc --noEmit` → sem erros
- Badge: `frontend/src/components/ui/badge.vue` foi deletado, mas `badge/index.ts` re-exporta de `Badge.vue` — import `from '@/components/ui/badge'` resolve corretamente

## TODO #1 — IN PROGRESS: Fix WhatsApp OTP token injection

### Alteração realizada

**Frontend — `frontend/src/views/Login.vue`:**
- Linhas 215-219: adicionado `supabase.auth.setSession()` após receber `access_token` da API
- Troca: `router.push('/dashboard')` → `router.push('/agenda')` (dashboard é rota dormente)

Antes:
```typescript
const res: any = await api.post('/auth/whatsapp/verify-code', { ... })
// nada com o token
resetWhatsappFlow()
router.push('/dashboard')
```

Depois:
```typescript
const res: any = await api.post('/auth/whatsapp/verify-code', { ... })
if (res?.access_token) {
  await supabase.auth.setSession({
    access_token: res.access_token,
    refresh_token: '',  // custom JWT não tem refresh token
  })
}
// ... restante igual
router.push('/agenda')
```

### O que falta verificar no TODO #1

1. **Testar fluxo ponta a ponta:**
   - Frontend chama `/auth/whatsapp/request-code` → backend envia OTP via WhatsApp
   - Frontend chama `/auth/whatsapp/verify-code` → backend retorna `access_token`
   - Frontend injeta no Supabase session → `onAuthStateChange` dispara → `user` ref atualiza
   - Router guard vê `authUser.value` autenticado → permite acesso
   - API calls subsequentes incluem `Authorization: Bearer <token>`

2. **Possíveis problemas:**
   - `setSession` com `refresh_token: ''` pode não ser aceito em algumas versões do supabase-js. Conferir se a versão instalada suporta.
   - Token custom (24h TTL, sem refresh) — se o token expirar, usuário é deslogado. Por enquanto aceitável, mas idealmente migrar para Supabase Auth nativo com refresh tokens.
   - Email signup flow também usa `router.push('/dashboard')` (linha 271) — conferir se `/dashboard` está ativo. A rota foi comentada na limpeza.

3. **Owner/God access:**
   - OWNER_EMAILS_CSV em `backend/app/services/auth.py:12` já inclui `julio.cezar777@gmail.com`
   - Para ativar: criar usuário no Supabase Auth com esse email, logar via email/senha
   - WhatsApp OTP cria usuário com phone, não email — owner detection depende de email. Precisa associar email ao usuário criado via WhatsApp ou logar via email depois.

## TODO #3 — PENDING: Criar WhatsApp webhook live feed

### Nada iniciado. Escopo definido em:

`/Users/juliocezar/Dev/PsicoSecretary-/.planning/todos/pending/create-whatsapp-webhook-live-feed.md`

**Resumo do escopo:**
- Backend: `GET /admin/whatsapp/webhook-events` no `admin.py` (owner-only)
  - Query `chat_messages` com filtros: limit, direction, instance, before (cursor)
- Frontend: nova view `AdminWebhookLog.vue`
  - Tabela: timestamp, direction (badge), instance, body (truncado), status
  - Auto-refresh 10s (toggle), filtro por direção, click expande body, load more
  - Rota: `/admin/webhook-log`

### Pontos de atenção:
- Adicionar rota no `perspectiveAccess.ts` (owner)
- Adicionar link no Navbar (menu Administração)
- `chat_messages` já é populado pelo webhook handler em `whatsapp.py:474`

## Arquivos modificados (não commitados)

```
 M backend/app/main.py                          # admin_router reabilitado
 M frontend/src/router/index.ts                 # AdminIntegrations import + rota
 M frontend/src/config/perspectiveAccess.ts     # /admin/integrations na whitelist
 M frontend/src/components/layout/Navbar.vue    # Link Integrações + MessageSquare icon
 M frontend/src/views/Login.vue                 # setSession + /agenda fix
```

## Arquivos novos (não commitados)

```
?? .planning/notes/whatsapp-dual-instance-architecture.md
?? .planning/notes/session-summary-2026-05-31.md
?? .planning/todos/pending/fix-whatsapp-otp-supabase-session.md
?? .planning/todos/pending/re-enable-admin-whatsapp-integrations.md
?? .planning/todos/pending/create-whatsapp-webhook-live-feed.md
?? .planning/todos/completed/modular-cleanup-v1.md
?? .planning/todos/completed/firestore-postgresql-inventory.md
```

## Próximos passos (ordem)

1. **Terminar TODO #1** — Verificar se `setSession` com empty refresh_token funciona na versão do supabase-js instalada. Testar fluxo WhatsApp OTP completo.
2. **Corrigir email login redirect** — `handleAuth` linha 271 ainda redireciona pra `/dashboard` (dormente). Mudar pra `/agenda`.
3. **TODO #3** — Implementar webhook live feed (backend endpoint + frontend view).
4. **Testar em prod** — Configurar `AUTH_WHATSAPP_INSTANCE_NAME` no ambiente de produção, conectar instância via QR code no `/admin/integrations`, testar fluxo OTP real.
5. **Google OAuth** — Capturado como ideia, não priorizado.

---

*Gerado para limpeza de contexto. Sessão iniciada em 2026-05-30, interrompida 2026-05-31.*
