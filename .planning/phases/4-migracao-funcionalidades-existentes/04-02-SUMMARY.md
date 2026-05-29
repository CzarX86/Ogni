# Plan 04-02: Invitations Migration -- Summary

**Executed:** 2026-05-29
**Duration:** 1 session
**Status:** COMPLETE

## Tasks Completed

### Task 1: Migrate invitations.py data layer from firebase_service to supabase-py

**Files created:**
- `supabase/migrations/00018_create_notification_subscriptions.sql` -- New table for Web Push subscriptions (replaces Firestore `notification_subscriptions` collection)

**Files modified:**
- `backend/app/api/invitations.py` -- All FirebaseService calls replaced with supabase-py equivalents

**Changes:**
- Replaced `from app.services.firebase import firebase_service` with `from app.services.supabase import get_supabase_client`
- `_get_invitation_by_token`: swapped `firebase_service.list(...)` to `supabase.table("invitations").select("*").eq("token", token).limit(1).execute()`
- `_assert_invitation_is_pending`: swapped `firebase_service.update(...)` to `supabase.table("invitations").update(...).eq("id", ...).execute()`
- `_upsert_push_subscription_for_invitation`: swapped `firebase_service.db.collection(...).document(...).set(...)` to `supabase.table("notification_subscriptions").upsert(...)`
- `_send_invitation_push_fallback`: swapped `firebase_service.db.collection(...).where(...).stream()` to `supabase.table("notification_subscriptions").select("*").eq(...)` with dict-based iteration
- `create_invitation`: swapped `firebase_service.get("patients", ...)` and `firebase_service.create("invitations", ...)` to supabase-py equivalents
- `get_invitation_details`: swapped `firebase_service.get("psychologists", ...)` to `supabase.table("psychologists").select("*")`
- `register_patient`: swapped all patient/invitation CRUD operations to supabase-py patterns with proper tenant isolation
- No endpoint signatures or response shapes changed

**Verification:**
- `get_supabase_client` references: 9
- `from app.services.supabase import get_supabase_client`: 1
- `firebase_service` references: 0
- `supabase.table("invitations")` pattern: present throughout

### Task 2: Connect PatientInvitation.vue to migrated API endpoints

**Files modified:**
- `frontend/src/views/PatientInvitation.vue`

**Changes:**
- Updated error state copy to match UI-SPEC: "Algo deu errado" heading, "Tente novamente ou contate o suporte se o problema persistir." fallback text
- Added `aria-label` attributes to all interactive elements (5 total): back button, push notification button, upload photo button, remove photo button, submit button
- View already uses `api.ts` for all backend communication -- no Firebase SDK imports for data operations

**Verification:**
- UI-SPEC copy present: confirmed
- `aria-label` attributes: 5
- Firebase SDK references: 0

## Key Decisions

- **New migration 00018:** The Web Push subscription storage (`notification_subscriptions`) had no existing PostgreSQL table. Created migration to replace the Firestore collection.
- **Public endpoint pattern:** Token-based public endpoints (`get_invitation_details`, `register_patient`, `subscribe_push_fallback`) use service_role key without `psychologist_id` filter for token lookups, per the established pattern.

## Files Affected

| File | Action |
|------|--------|
| `supabase/migrations/00018_create_notification_subscriptions.sql` | CREATE |
| `backend/app/api/invitations.py` | MODIFY |
| `frontend/src/views/PatientInvitation.vue` | MODIFY |
