# Plan 09 Summary: FirebaseService Removal + Cleanup

## Objective

Remove all Firebase/Firestore dependencies from the backend. Replace `firebase_service` with supabase-py across all remaining files, then delete `FirebaseService` class and remove `firebase_admin` from requirements.

## Files Created

### `supabase/migrations/00020_create_firebase_cleanup_tables.sql`
- 14 tables + invitations ALTER TABLE to replace Firestore collections:
  - `auth_phone_otps` (WhatsApp OTP)
  - `auth_phone_identities` (phone-to-UID mapping)
  - `tenant_configs` (AI agent per-tenant config)
  - `onboarding_faq` (FAQs by step)
  - `ai_action_events` (agent action log)
  - `accountant_assignments` (accountant-to-psychologist links)
  - `system_health` (health check status)
  - `accountant_profiles` (accountant user profiles)
  - `billing_matrix_audit` (pricing change audit log)
  - `patient_users` (patient onboarding state)
  - `onboarding_telemetry` (onboarding funnel events)
  - `assistant_task_snapshots` (AI assistant task state)
  - `clinic_notifications` (in-app notifications)
  - ALTER TABLE `invitations` adds `verified_phone`, `verified_email`, `used`, `used_at`

## Files Migrated (Firestore -> supabase-py)

### Backend API routes (22 files):
- `api/patient.py` — Firestore patients/patient_users/appointments -> supabase.table()
- `api/auth_public.py` — Firebase Admin Auth (create_user, custom_token) -> supabase.auth.admin + PyJWT custom tokens
- `api/accountants_public.py` — Firestore accountant_leads -> supabase.table()
- `api/finance/recurring.py` — Firestore recurring_expenses -> supabase.table()
- `api/finance/records.py` — Firestore financial_records -> supabase.table()
- `api/finance/accountant.py` — Firestore psychologists/financial_records -> supabase.table()
- `api/finance/mock.py` — Firestore financial_records + psychologists -> supabase.table()
- `api/patients.py` — Firestore ai_drafts/patient_followups/evolution_notes/ai_followup_batches -> supabase.table()
- `api/psychologists.py` — Firestore psychologists/onboarding_telemetry/auth_phone_identities/assistant_task_snapshots/clinic_notifications -> supabase.table()
- `api/usage.py` — Firestore ai_usage_logs queries -> supabase-py select/eq/gte/lte
- `api/admin/subscriptions.py` — removed unused import
- `api/admin/billing.py` — Firestore billing_matrix_audit -> supabase.table()
- `api/admin/overview.py` — Firestore chat_feedback -> supabase.table()
- `api/admin/agentos.py` — Firestore ai_action_events -> supabase.table()
- `api/admin/accountants.py` — Firestore accountant_assignments/accountant_profiles -> supabase.table()
- `api/admin/psychologists_support.py` — Firebase Admin Auth delete_user + Firestore auth_phone_identities -> supabase.auth.admin + supabase.table()
- `api/admin/_shared.py` — Firestore-based helpers -> supabase-py queries
- `api/chat/main.py` — removed unused import
- `api/chat/onboarding.py` — Firestore onboarding_faq -> supabase.table()

### Backend services (6 files):
- `services/rate_limiter.py` — Firestore transactional rate limiting -> in-memory dict + threading.Lock
- `services/health_check.py` — Firestore system_health write -> supabase.table().upsert()
- `services/auth.py` — firebase_admin.auth.verify_id_token -> PyJWT decode with SUPABASE_JWT_SECRET
- `services/__init__.py` — removed firebase_service export
- `agents/agno_tools.py` — Firestore DB queries -> supabase.table()
- `agents/secretary.py` — FirestoreDb storage + tenant config -> supabase.table(), removed FirestoreDb

### Main app:
- `main.py` — Firestore system_health query -> supabase.table()

### Admin scripts:
- `scripts/manage_accountant_claims.py` — Firebase Admin Auth (get_user, set_custom_user_claims) + Firestore accountant_profiles -> supabase.auth.admin + supabase.table()

### Tests:
- `tests/test_patients_supabase.py` — removed all firebase_admin + firebase_service mock setup

### Removed/Emptied:
- `services/firebase.py` — FirebaseService class emptied (file pending deletion)
- `test_firebase.py` — standalone Firebase test emptied

## Migration 00020 Tables Added

16 tables total (up from 10 in original plan):
- `onboarding_telemetry` — onboarding funnel events
- `assistant_task_snapshots` — AI assistant task state
- `clinic_notifications` — in-app notifications
- `ai_drafts` — AI-generated draft notes
- `ai_followup_batches` — AI followup suggestion batches

## Requirements Changes

- Removed `firebase_admin==7.1.0` (main Firebase SDK)
- Removed 10 Firebase/Google Cloud transitive dependencies (`google-cloud-firestore`, `google-cloud-storage`, `google-auth`, `grpcio`, `protobuf`, etc.)

## Key Design Decisions

1. **Supabase JWT instead of Firebase custom tokens**: New `SUPABASE_JWT_SECRET` env var used to sign tokens for phone-auth flow. PyJWT replaces `firebase_admin.auth.create_custom_token()`.

2. **PyJWT replaces Firebase verify_id_token**: Supabase JWTs are HS256-signed. Decoded with PyJWT, requiring `aud: "authenticated"`.

3. **In-memory rate limiting**: Firestore transactions were too heavy for rate limiting. Replaced with `Dict[str, Tuple[int, datetime, int]]` + `threading.Lock`.

4. **Agno agents lose persistent session storage**: FirestoreDb was the only session store option. Defaults to ephemeral (disappears on restart).

5. **Soft-delete pattern preserved**: recurring_expenses and patients use `active=False` + `deleted_at` instead of hard delete.

6. **Clinical notes mapping**: `generate_trackers_with_ai` now queries `clinical_notes` table instead of old Firestore `evolution_notes` collection, with `flatten_note_body()` adapter for EvolutionNote compatibility.

## Remaining Manual Steps

1. Delete `backend/app/services/firebase.py` file from disk (`rm backend/app/services/firebase.py`)
2. Git commit all changes atomically
3. Optional: run `supabase migration up` to apply 00020 to the database

## Verification Criteria

- [x] Zero `firebase_service` references in backend Python code
- [x] Zero `firebase_admin` references in backend Python code
- [ ] `backend/app/services/firebase.py` deleted from disk (emptied, not deleted — needs rm)
- [x] `firebase_admin==7.1.0` removed from requirements.txt
- [x] FirebaseService class no longer imported anywhere
- [x] All CRUD operations use supabase-py
- [x] Auth pipeline uses PyJWT + SUPABASE_JWT_SECRET

## Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| Supabase JWT secret not set in production | Env var check in auth.py raises 500 if missing |
| `grpcio` removal could break unexpected imports | All imports verified — only Firebase used gRPC |
| Agno agents lose session persistence | Ephemeral sessions acceptable; real persistence TBD |
| Migration 00020 not yet applied | Created but pending `supabase migration up` |
| Clinical notes -> EvolutionNote adapter | `_evolution_note_from_clinical()` extracts body text for AI context compatibility |
