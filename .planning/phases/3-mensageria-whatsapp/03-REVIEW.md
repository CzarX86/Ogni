---
phase: 3-mensageria-whatsapp
reviewed: 2026-05-29T20:00:00Z
depth: standard
files_reviewed: 15
files_reviewed_list:
  - backend/app/api/attendance.py
  - backend/app/api/whatsapp.py
  - backend/app/main.py
  - backend/app/services/placeholder_engine.py
  - backend/app/services/whatsapp_dispatcher.py
  - frontend/src/components/patient/PatientChat.vue
  - frontend/src/components/settings/MessageTemplateEditor.vue
  - frontend/src/components/settings/WhatsAppNotificationToggles.vue
  - frontend/src/composables/useChat.ts
  - frontend/src/composables/useTemplates.ts
  - frontend/src/composables/useWhatsAppSettings.ts
  - frontend/src/services/whatsapp.ts
  - frontend/src/views/PatientDetails.vue
  - frontend/src/views/Settings.vue
  - supabase/migrations/00011_create_whatsapp_tables.sql
findings:
  critical: 3
  warning: 7
  info: 3
  total: 13
status: issues_found
---

# Phase 3: Code Review Report -- Mensageria WhatsApp

**Reviewed:** 2026-05-29T20:00:00Z  
**Depth:** standard  
**Files Reviewed:** 15  
**Status:** issues_found

## Summary

Reviewed 15 source files spanning the WhatsApp messaging pipeline: SQL migration (tables, RLS, seed data), backend dispatcher, placeholder engine, webhook handling, scheduler integration in main.py, and the full Vue/TypeScript frontend (composables, components, views, service layer).

Three critical issues were identified: (1) the automated message dispatch pipeline is broken -- confirmation and reminder messages are stored in the outbox but never actually sent; (2) HTML sanitization corrupts both inbound and outbound message content due to double-escaping; (3) the webhook endpoint has no authentication or signature verification. Seven warnings cover race conditions, incomplete feature toggles, unsafe API usage patterns, and fragile pagination.

---

## Critical Issues

### CR-01: WhatsApp webhook endpoint has no authentication or signature verification

**File:** `backend/app/api/whatsapp.py:468`  
**Issue:** The `POST /whatsapp/webhook` endpoint accepts any POST request without HMAC signature verification, API key check, or IP allowlisting. Any actor who discovers this URL can inject arbitrary `messages.upsert` and `messages.update` events. While `_sanitize_html` mitigates stored XSS, an attacker can still:
- Inject fake inbound messages into `chat_messages` (spam / impersonation)
- Falsify delivery or read statuses via `messages.update`

The codebase has a separate `webhooks.py` module that implements proper HMAC-SHA256 verification (referencing `EVOLUTION_WEBHOOK_SECRET`), but the webhook in `whatsapp.py` does not use it.

**Fix:** Add signature verification using the same pattern as `webhooks.py`. Verify a shared secret via header (e.g. `x-evolution-signature`) using HMAC-SHA256 before processing any payload. At minimum, validate that the request originates from a trusted source.

```python
@router.post("/webhook")
async def whatsapp_webhook(
    payload: dict,
    request: Request,
    x_evolution_signature: Optional[str] = Header(None),
):
    if not _verify_webhook_signature(await request.body(), x_evolution_signature):
        logger.warning("Invalid webhook signature")
        return {"ok": True}  # Return 200 to avoid revealing the endpoint
    # ... existing logic ...
```

---

### CR-02: Automated messages (confirmations + reminders) are enqueued but never dispatched

**File:** `backend/app/services/whatsapp_dispatcher.py:340-345`  
**Issue:** The retry queue's query for pending messages excludes all freshly enqueued records because it requires `next_retry_at <= now`:

```python
.in_("status", ["retrying", "pending"]) \
.lte("next_retry_at", now.isoformat()) \
```

In PostgreSQL, `NULL <= timestamp` evaluates to `NULL` (falsy), so messages inserted with `status = 'pending'` and no `next_retry_at` (NULL) are never picked up. This affects two insertion points:

1. `maybe_enqueue_confirmation` in `attendance.py:133-146` -- confirmation messages when appointment status changes to "confirmado"
2. `check_whatsapp_reminders` in `main.py:145-158` -- reminder messages for appointments at 24h and 1h intervals

Neither function calls `send_text_reliable` -- they only upsert a row into `whatsapp_outbox` and return. The `process_retry_queue` scheduler (every 1 minute) is the intended consumer, but its query silently skips these rows. Result: every automated confirmation and reminder message is silently lost.

**Files affected:** `attendance.py`, `main.py`, `whatsapp_dispatcher.py` (all three files must agree on a dispatch strategy)

**Fix:** The retry query must also match pending messages without a scheduled retry time. Change the query to include `next_retry_at IS NULL`:

```python
from datetime import datetime, timezone
# ... inside process_retry_queue:
now = _utc_now()
# Use supabase's raw filter or .or_() to include null next_retry_at
result = self.supabase.table("whatsapp_outbox") \
    .select("*") \
    .in_("status", ["retrying", "pending"]) \
    .lte("next_retry_at", now.isoformat()) \
    .or_("next_retry_at.is.null,status.eq.pending") \
    .limit(limit) \
    .execute()
```

Alternatively, set `next_retry_at` to `now()` at insertion time in `maybe_enqueue_confirmation` and `check_whatsapp_reminders`.

---

### CR-03: HTML sanitization corrupts message content for both inbound and outbound messages

**File:** `backend/app/api/whatsapp.py:538,678`  
**Issue:** The `_sanitize_html` function (which calls `html.escape(text, quote=True)`) is applied to message bodies in two places, both incorrectly:

1. **Outbound** (line 678): Outgoing messages from the psychologist are HTML-escaped before being sent via the WhatsApp API. WhatsApp sends plain text, not HTML. A message like "Lembre-se: A < B" is sent as "Lembre-se: A &lt; B", and the patient sees the literal `&lt;`.

2. **Inbound** (line 538): Incoming messages from patients are HTML-escaped before being stored in `chat_messages.body`. The frontend renders this with Vue's `{{ msg.body }}` (text interpolation), which performs its own HTML escaping. This results in double-escaping: an inbound message `<script>` is stored as `&lt;script&gt;`, and Vue renders it as `&amp;lt;script&amp;gt;` in the DOM, showing the literal text `&lt;script&gt;`.

The correct approach: store raw message text in the database and let the presentation layer (Vue `{{ }}`) handle escaping.

**Fix:** Remove `_sanitize_html` from both insertion points. Vue's `{{ msg.body }}` in `PatientChat.vue:154` already provides output encoding for XSS protection. For outbound messages, WhatsApp API accepts plain text -- no HTML escaping needed.

```python
# Before sending (line 678):
send_result = await whatsapp_service.send_message(
    instance_name, normalized_phone, body.body.strip(),
)

# Before storing inbound (line 538):
supabase.table("chat_messages").insert({
    ...
    "body": message_text,  # Store raw, not html.escape'd
    ...
}).execute()
```

---

## Warnings

### WR-01: Race condition in `send_text_reliable` allows duplicate sends

**File:** `backend/app/services/whatsapp_dispatcher.py:210-276`  
**Issue:** The method performs a SELECT to check for existing idempotency_key, then an UPSERT, then calls `whatsapp_service.send_message()`. Both the check and the send happen outside a database transaction. If two concurrent requests arrive with the same `idempotency_key`:

1. Request A: SELECT returns no existing row (or a retrying row)
2. Request B: SELECT also returns no existing row (or a retrying row)
3. Request A: UPSERT creates/updates the row
4. Request A: `whatsapp_service.send_message()` sends the message
5. Request B: UPSERT updates the existing row (overwrites attempts to stale value from line 269)
6. Request B: `whatsapp_service.send_message()` sends a second copy

The `on_conflict="idempotency_key"` handles the insert conflict, but does not prevent the second send because no lock serializes the check-and-send sequence.

**Fix:** Use a PostgreSQL advisory lock or `SELECT ... FOR UPDATE` to serialize concurrent access for the same idempotency_key. Alternatively, check the status field again immediately before calling `send_message`, gated by an atomic UPDATE:

```python
# After upsert, atomically claim the message for sending
claim = self.supabase.table("whatsapp_outbox") \
    .update({"status": "dispatching"}) \
    .eq("idempotency_key", idempotency_key) \
    .in_("status", ["pending", "retrying"]) \
    .execute()
if not claim.data:
    return {"ok": False, "status": "already_claimed", ...}
# Only proceed with send if we successfully claimed
```

---

### WR-02: Inbound messages from unknown phone numbers silently fail (NOT NULL violation)

**File:** `backend/app/api/whatsapp.py:527-549`  
**Issue:** When `_process_webhook_upsert` receives an inbound message from a phone number not found in the `patients` table, `patient_id` is set to `None`. The subsequent INSERT into `chat_messages` includes `"patient_id": None`, but the column is defined as `NOT NULL` in the migration (`patient_id uuid not null`). This raises a PostgreSQL NOT NULL violation, caught by the outer try/except at line 492, which logs the error and discards the message.

The psychologist never learns that someone tried to message them from an unknown number.

**Fix:** Either (a) create a notification for the psychologist about the unknown caller, or (b) skip the INSERT early with a clear log message, or (c) allow `patient_id` to be nullable with a foreign key `on delete set null`. Option (a) is recommended:

```python
if not patient_id:
    logger.warning("Dropping inbound message from unknown phone=%s", phone)
    # Optionally create a clinic_notification for the psychologist
    supabase.table("clinic_notifications").insert({
        "tenant_id": psychologist_id,
        "title": "Mensagem recebida de numero desconhecido",
        "message": f"Telefone: {phone}",
        "type": "whatsapp_unknown_sender",
        "created_at": "now()",
    }).execute()
    return
```

---

### WR-03: `trigger_moment` setting is defined but never checked

**File:** `backend/app/api/attendance.py:58`  
**Issue:** The `DEFAULT_WHATSAPP_SETTINGS` and API schema include a `trigger_moment` setting (`"agendamento"`, `"confirmacao"`, or `"ambos"`) intended to control when auto-confirmation messages are sent. However, `maybe_enqueue_confirmation` is always called on the `"confirmado"` transition regardless of this setting. The "agendamento" and "ambos" options have no effect. (The confirmation fires on every status change to `"confirmado"`.)

**Fix:** In `update_appointment_status_internal`, check `trigger_moment` before calling `maybe_enqueue_confirmation`. For `trigger_moment == "ambos"`, also fire when transitioning *to* `"agendado"`. Read the setting from `psychologists.settings.whatsapp.trigger_moment` before dispatching.

---

### WR-04: `PatientDetails` sends the entire patient object in PUT requests, risking overwrites

**File:** `frontend/src/views/PatientDetails.vue:212-229`  
**Issue:** Contract acceptance toggling sends the entire `patient.value` object (which was fetched at page load time) as a PUT payload. Between the initial fetch and the PUT, other fields could have been modified server-side (patient name, phone, notification settings by another session). Sending the full stale object can revert those changes.

```typescript
await api.put(`/patients/${patientId}`, {
    ...patient.value,     // entire stale patient object
    contract_acceptance: currentAcceptance
})
```

This pattern repeats at line 225 and 227.

**Fix:** Send only the fields that changed:

```typescript
await api.put(`/patients/${patientId}`, {
    contract_acceptance: currentAcceptance,
    contract_status: newStatus,
})
```

---

### WR-05: Polling uses `created_at` cursor for pagination, which is not unique

**File:** `frontend/src/composables/useChat.ts:80`  
**Issue:** Cursor-based pagination uses `oldest.created_at` as the pagination cursor:

```typescript
await fetchMessages({ limit: 50, before: oldest.created_at });
```

Two messages can share the same `created_at` timestamp (same microsecond), causing skipped or duplicated messages during pagination. The cursor should use a unique column.

**Fix:** Use `id` (UUID) as the cursor, or use a composite cursor `(created_at, id)`. Adjust the backend endpoint to accept an `id` cursor or a compound cursor parameter:

```typescript
const oldest = messages.value[0];
await fetchMessages({ limit: 50, before_id: oldest.id, before_date: oldest.created_at });
```

---

### WR-06: `next_retry_at` not set on initial insert for confirmation/reminder messages

**File:** `backend/app/api/attendance.py:133-146`, `backend/app/main.py:145-158`  
**Issue:** Both `maybe_enqueue_confirmation` and `check_whatsapp_reminders` insert messages into `whatsapp_outbox` without setting `next_retry_at`. While the primary fix is CR-02's query change, setting `next_retry_at` at insertion time is a defense-in-depth measure that makes each insertion self-documenting about when the first send attempt should happen.

**Fix:** Set `next_retry_at` to `now()` at insertion time:

```python
supabase.table("whatsapp_outbox").upsert({
    ...
    "next_retry_at": datetime.now(timezone.utc).isoformat(),
    ...
}, on_conflict="idempotency_key").execute()
```

---

### WR-07: Empty catch in `useChat` silently swallows polling errors

**File:** `frontend/src/composables/useChat.ts:57-59`  
**Issue:** The `refreshUnreadCount` polling catch block is completely empty:

```typescript
const refreshUnreadCount = async () => {
    try {
        const data = await whatsappService.getUnreadCount();
        unreadCount.value = data.count;
    } catch {
        // Silently fail
    }
};
```

This runs every 15 seconds as part of `startPolling`. If the endpoint consistently fails (e.g., auth token expired), the error is silently swallowed and the `connectionLost` banner in the UI is never shown (the `connectionLost` ref is defined but never set to `true` anywhere).

**Fix:** Set `connectionLost` in the catch block, or at minimum log the error:

```typescript
} catch {
    connectionLost.value = true;
}
```

---

## Info

### IN-01: `process_webhook_event` in dispatcher may be redundant with webhook handler in `whatsapp.py`

**File:** `backend/app/services/whatsapp_dispatcher.py:368-407`  
**Issue:** The dispatcher's `process_webhook_event` method handles status updates from Evolution API webhooks using a `READ`/`DELIVERY`/`SENT` string-matching heuristic. The same logic is handled differently in `whatsapp.py:460-573` via a `WEBHOOK_STATUS_MAP` dict and dedicated `_process_webhook_upsert` / `_process_webhook_update` functions. Having two separate paths for the same concern creates a risk of inconsistent behavior. The dispatcher version uses `event_name.upper()` and `in` checks on string fragments (e.g., `"READ" in event_name`), which is more fragile than an exact match.

---

### IN-02: `tolerance_minutes` field in `reminders_config` is defined but never used

**File:** `backend/app/main.py:87-88`  
**Issue:** The `reminders_config` list includes a `tolerance_minutes` field (5 for 1h, 15 for 24h), but the actual query window is computed via `timedelta(hours=hours_before +/- 0.5)` (30-minute window). The `tolerance_minutes` values are unreferenced, creating confusion about the intended tolerance.

---

### IN-03: Seed data migration selects the first psychologist rather than a specific local dev user

**File:** `supabase/migrations/00011_create_whatsapp_tables.sql:180`  
**Issue:** The seed block selects `id into v_psychologist_id from public.psychologists limit 1`. In a multi-tenant production environment, this attaches 5 default templates to whichever psychologist happens to be first in the table (by insertion order, not by any deterministic criteria). The comment mentions "local-dev-user", but the query doesn't target a specific user. If this migration runs in production against an existing database, a real psychologist could receive default templates that may not be appropriate for their practice.

---

_Reviewed: 2026-05-29T20:00:00Z_  
_Reviewer: Claude (gsd-code-reviewer)_  
_Depth: standard_
