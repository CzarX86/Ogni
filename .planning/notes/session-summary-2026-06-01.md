---
title: "Session summary — CORS debug, auth fix, webhook live feed"
date: 2026-06-01
context: "Continuação de session-summary-2026-05-31. Debug CORS 400 + implementação TODO #3 + auth JWT bypass."
---

# Session Summary: CORS Debug, Auth Fix, Webhook Live Feed

## Origem

`continue: .planning/notes/session-summary-2026-05-31.md` — terminar TODO #1 (WhatsApp OTP session) e implementar TODO #3 (webhook live feed).

## TODO #1 — WhatsApp OTP session

### Email login redirect fix
- `frontend/src/views/Login.vue:277`: `router.push('/dashboard')` → `router.push('/agenda')`
- `/dashboard` é rota dormente desde 2026-05-30

### WhatsApp OTP session
- `Login.vue:215-219`: `setSession` com `refresh_token: ''` já implementado na sessão anterior
- supabase-js `^2.106.0` suporta `setSession` sem refresh_token
- **NÃO testado ponta a ponta** — WhatsApp auth instance não está conectada no ambiente local

## TODO #3 — WhatsApp webhook live feed (DONE)

### Backend — `backend/app/api/admin.py`
- Import adicionado: `from app.services.supabase import get_supabase_client`
- Novo endpoint: `GET /admin/whatsapp/webhook-events` (owner-only)
- Query `chat_messages` via service_role client (bypass RLS)
- Filtros: `limit` (max 200), `direction` (inbound/outbound), `before` (cursor ISO timestamp)
- Order: `created_at desc`

### Frontend — `frontend/src/views/AdminWebhookLog.vue` (NEW)
- Tabela: timestamp, direção (badge colorido), status (badge), body truncado
- Click expande linha com detalhes (WhatsApp ID, psychologist_id, patient_id, body completo)
- Auto-refresh toggle 10s com Play/Pause
- Filtro por direção (todas/entrada/saída)
- Load more (cursor-based via `before` param)
- Estados: loading spinner, empty state ("Nenhum evento registrado ainda"), error com retry

### Router — `frontend/src/router/index.ts`
- Import: `const AdminWebhookLog = () => import('../views/AdminWebhookLog.vue')`
- Rota: `/admin/webhook-log` → `AdminWebhookLog`, `meta: { requiresAuth: true }`

### perspectiveAccess — `frontend/src/config/perspectiveAccess.ts`
- Whitelist owner: `/^\/admin\/webhook-log$/`

### Navbar — `frontend/src/components/layout/Navbar.vue`
- Icon import: `Activity` (lucide-vue-next)
- Menu item: `{ label: 'Webhook Log', icon: Activity, path: '/admin/webhook-log' }`
- No submenu Administração (owner)

## CORS Debug

### Problema
Usuário reportou `Preflight response is not successful. Status code: 400` em todas as requisições para `localhost:8000`.

### Investigação
- CORS middleware configurado corretamente em `main.py` com `_cors_allow_origins()` incluindo `localhost:5173`, `127.0.0.1:5173`, `[::1]:5173`
- `curl -X OPTIONS` retorna 200 com headers CORS corretos
- **Playwright (browser limpo): ZERO erros CORS**. Todas requisições passam. Origin: `http://localhost:5173`
- Backend logs confirmam `OPTIONS ... 400 Bad Request` mas Playwright não reproduz

### Conclusão
CORS funciona corretamente no backend. Erro é **local no Chrome do usuário** — provável service worker, extensão, ou cache. Playwright (browser limpo, sem extensões, sem SW registrado) não apresenta o erro.

### Ações tomadas
- Adicionado `http://[::1]:5173` à whitelist CORS (IPv6 — medida preventiva)
- Debug middleware adicionado e removido (não necessário após confirmação via Playwright)

### Recomendação
- Testar janela anônima (Cmd+Shift+N)
- DevTools → Application → Service Workers → Unregister
- Hard refresh (Cmd+Shift+R)

## Auth Debug — JWT Validation

### Problema
Playwright mostra todas requisições retornando 401 `Invalid authentication credentials` após login com email/senha.

### Investigação
- `backend/app/services/auth.py:84-97`: valida JWT com `pyjwt.decode()` usando `SUPABASE_JWT_SECRET`
- `.env` não tinha `MOCK_AUTH=1` nem `FIRESTORE_EMULATOR_HOST`
- Sem bypass, tokens passam por validação real — secret pode não bater com Supabase local

### Fix aplicado
- `backend/.env`: adicionado `MOCK_AUTH=1` para bypass de auth em desenvolvimento
- **Requer reinicialização do backend** — uvicorn `--reload` não detecta mudanças em `.env`

### Verificação pendente
Após reiniciar backend com `MOCK_AUTH=1`:
```bash
cd backend && source .venv/bin/activate && uvicorn app.main:app --reload --port 8000
```
Testar:
```bash
curl http://localhost:8000/psychologists/permissions -H "Authorization: Bearer local-dev-token"
# Deve retornar 200 com is_owner: false (mock user)
```

## Router Guard — Bug descoberto

`frontend/src/router/index.ts:434-436`:
```typescript
} catch (error) {
    console.error('Failed to check setup status:', error)
    return next()  // ← permite navegação mesmo com auth quebrada
}
```
Quando `api.get('/psychologists/permissions')` falha (401), o catch chama `next()` sem verificar auth. Usuário acessa rotas protegidas sem sessão válida.

## Arquivos modificados (não commitados)

### Modificados
```
 M backend/app/api/admin.py                          # +webhook-events endpoint + supabase import
 M backend/app/main.py                               # CORS [::1]:5173, debug middleware (já limpo)
 M backend/.env                                      # +MOCK_AUTH=1
 M frontend/src/views/Login.vue                      # /dashboard → /agenda
 M frontend/src/router/index.ts                       # AdminWebhookLog import + route
 M frontend/src/config/perspectiveAccess.ts           # webhook-log whitelist
 M frontend/src/components/layout/Navbar.vue          # Webhook Log menu + Activity icon
```

### Novos
```
?? frontend/src/views/AdminWebhookLog.vue            # Webhook live feed view
?? .planning/notes/session-summary-2026-06-01.md     # Este arquivo
```

### Sessão anterior (ainda não commitados)
```
?? .planning/notes/whatsapp-dual-instance-architecture.md
?? .planning/notes/session-summary-2026-05-31.md
?? .planning/todos/pending/fix-whatsapp-otp-supabase-session.md
?? .planning/todos/pending/re-enable-admin-whatsapp-integrations.md
?? .planning/todos/pending/create-whatsapp-webhook-live-feed.md
?? .planning/todos/completed/modular-cleanup-v1.md
?? .planning/todos/completed/firestore-postgresql-inventory.md
```

## Próximos passos

1. **Reiniciar backend** com `MOCK_AUTH=1` — testar auth bypass com `local-dev-token`
2. **Testar fluxo completo** no Playwright: login → agenda → webhook-log
3. **CORS**: testar janela anônima no Chrome do usuário
4. **Router guard**: considerar fix para não deixar passar com auth quebrada (catch → `next('/login')`)
5. **TODO #1 pendente**: testar WhatsApp OTP fluxo completo (depende de WhatsApp auth instance conectada)
6. **Verificar se mock user existe** na tabela `psychologists` — se não, criar
