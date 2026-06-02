---
title: "Create WhatsApp webhook live feed"
date: 2026-05-30
priority: medium
---

# Create WhatsApp Webhook Live Feed

## Scope

New admin view showing webhook events (messages in/out) in a live-feed table format. Metadata + body, no complex UI.

## Backend

### New endpoint: `GET /admin/whatsapp/webhook-events`

Query `chat_messages` table for webhook events. Supports:
- `?limit=50` (default)
- `?direction=inbound|outbound` filter
- `?instance=` filter by instance name
- `?before=` cursor for pagination

Response shape:
```json
{
  "events": [
    {
      "id": "...",
      "direction": "inbound",
      "body": "text",
      "status": "received",
      "instance": "tenant_xxx",
      "patient_id": "...",
      "whatsapp_message_id": "wamid.xxx",
      "created_at": "2026-05-30T..."
    }
  ],
  "has_more": true
}
```

Add to `admin.py` (owner-only).

## Frontend

### New view: `frontend/src/views/AdminWebhookLog.vue`

Simple table component:
- Columns: Timestamp, Direction (in/out badge), Instance, Body (truncated), Status
- Auto-refresh every 10s (toggle on/off)
- Click row → expand to show full body
- Filter by direction (inbound/outbound/all)
- Load more button (cursor-based pagination)

Route: `/admin/webhook-log` (admin-only, requires auth + owner role).

## Acceptance criteria

- [ ] Admin sees live feed of WhatsApp webhook events
- [ ] Table shows timestamp, direction, instance, body, status
- [ ] Click row expands full message body
- [ ] Direction filter works
- [ ] Auto-refresh toggle
- [ ] Load more pagination
- [ ] Non-owner gets 403
