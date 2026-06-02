---
title: "Re-enable admin WhatsApp auth-instance routes + AdminIntegrations view"
date: 2026-05-30
priority: high
---

# Re-enable Admin WhatsApp Auth-Instance + Integrations View

## Scope

Re-enable the pieces that were commented out during cleanup (commit 683b61da) for WhatsApp auth-instance management.

## Backend: Re-enable auth-instance routes

**File:** `backend/app/main.py`

Uncomment `admin_router` import and include:
```python
from app.api.admin import router as admin_router
app.include_router(admin_router)
```

The monolithic `admin.py` was reduced to only 3 WhatsApp auth-instance routes:
- `GET /admin/whatsapp/auth-instance/status`
- `POST /admin/whatsapp/auth-instance/connect`
- `POST /admin/whatsapp/auth-instance/disconnect`

All other `/admin/*` routes were extracted to sub-routers (which remain commented — do NOT re-enable those).

Also check: `backend/app/api/admin/_shared.py` — `_ensure_owner` dependency must be importable.

## Frontend: Re-enable AdminIntegrations route

**File:** `frontend/src/router/index.ts`

1. Uncomment import:
```typescript
const AdminIntegrations = () => import('../views/AdminIntegrations.vue')
```

2. Uncomment route:
```typescript
{
  path: '/admin/integrations',
  name: 'AdminIntegrations',
  component: AdminIntegrations,
  meta: { requiresAuth: true },
}
```

## Frontend: Re-enable AdminDashboard route (needed as admin shell)

`AdminIntegrations.vue` likely renders inside an admin layout/shell. Check if `AdminDashboard.vue` route needs re-enabling for navigation to `/admin/integrations`.

At minimum, the route `/admin/integrations` must be accessible. If AdminDashboard provides the admin layout shell, its route must also be active.

## Acceptance criteria

- [ ] Admin user can navigate to `/admin/integrations`
- [ ] Page shows WhatsApp auth-instance status (connected/disconnected/config state)
- [ ] "Conectar" button generates QR code or pairing code
- [ ] QR code is scannable from WhatsApp
- [ ] "Desconectar" button disconnects the instance
- [ ] Status refreshes correctly
- [ ] Non-owner users cannot access this page (403)
