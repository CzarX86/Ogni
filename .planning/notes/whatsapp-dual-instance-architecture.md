---
title: "WhatsApp dual-instance architecture"
date: 2026-05-30
context: "/gsd:explore — melhorar experiência de cadastro e login"
---

# WhatsApp Dual-Instance Architecture

## Two purposes, two instances

### 1. Auth Instance (system-level)

**Purpose:** Send OTP codes for login/signup + system communications.
**Instance name:** `AUTH_WHATSAPP_INSTANCE_NAME` env var.
**Backend:** `admin.py` → `/admin/whatsapp/auth-instance/*` (status, connect, disconnect).
**Frontend:** `AdminIntegrations.vue` — admin-only view, QR code + pairing code.
**Current state:** Both routes/endpoints commented out during cleanup (2026-05-30).

### 2. Tenant Instance (per psychologist)

**Purpose:** Automated patient-psychologist communication (confirmations, reminders, chat).
**Instance name:** `tenant_{psychologist_uid}`.
**Backend:** `whatsapp.py` → `/whatsapp/*` (status, connect, disconnect, webhook, chat, templates, settings).
**Frontend:** `WhatsappSettings.vue` in Settings → WhatsApp tab. QR code + status.
**Current state:** Active and functional.

## Key files

- `backend/app/api/admin.py:49-129` — auth-instance routes (commented out in main.py)
- `backend/app/api/whatsapp.py:166-239` — tenant instance status/connect/disconnect
- `backend/app/api/whatsapp.py:474` — webhook receiver
- `frontend/src/views/AdminIntegrations.vue` — admin WhatsApp panel (route commented)
- `frontend/src/components/integrations/WhatsappSettings.vue` — tenant WhatsApp panel

## Webhook flow

Evolution API → `POST /whatsapp/webhook` → `_process_webhook_upsert` (inbound) / `_process_webhook_update` (status).
Messages stored in `chat_messages` table.
Webhook signature verified via HMAC-SHA256.
No log view exists yet for webhook events.
