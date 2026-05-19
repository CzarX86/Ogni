# Pitfalls Research: Firebase → Supabase Migration

**Date:** 2026-05-19
**Confidence:** HIGH

## Critical (7 pitfalls — will break the product)

### 1. RLS Silent Deny (No Policies = No Rows)
- **Warning sign**: Queries return 0 rows with no error message
- **Prevention**: Always define at least `FOR SELECT USING (psychologist_id = auth.uid())` on every table
- **Phase**: 1 (Schema creation)

### 2. RLS UPDATE Missing WITH CHECK
- **Warning sign**: User can UPDATE rows they shouldn't, or can't UPDATE rows they should
- **Prevention**: Always define both `USING (psychologist_id = auth.uid())` AND `WITH CHECK (psychologist_id = auth.uid())`
- **Phase**: 1 (Schema creation)

### 3. NoSQL-to-SQL: Embedded Arrays as JSONB
- **Warning sign**: Firestore subcollections or arrays become JSONB columns without proper indexing
- **Prevention**: Normalize into separate tables with foreign keys. Array fields that need querying become junction tables.
- **Phase**: 1 (Inventory & schema design)

### 4. ASAAS Webhook Idempotency Gaps
- **Warning sign**: Pix CONFIRMED events skipped, out-of-order delivery, duplicate processing
- **Prevention**: Store `asaas_event_id` as UNIQUE constraint. Process idempotently. Queue all webhook events through PGMQ.
- **Phase**: 2 (Billing)

### 5. LGPD: Clinical Data Mixed with Billing Data
- **Warning sign**: Clinical notes and payment records in same queryable table
- **Prevention**: Separate schemas or tables with different access patterns. Consent tracking table. Data deletion cascade.
- **Phase**: 1 (Schema design)

### 6. Multi-Tenant Isolation Bypass via service_role
- **Warning sign**: Background jobs or admin scripts that use service_role without tenant filtering
- **Prevention**: Always include `WHERE psychologist_id = $1` even with service_role. Code review gate.
- **Phase**: 1 (RLS design), Phase 4 (Cleanup audit)

### 7. Missing LGPD Consent Infrastructure
- **Warning sign**: No way to prove patient consented to data processing
- **Prevention**: `consents` table with `patient_id`, `type`, `granted_at`, `revoked_at`. UI for consent management.
- **Phase**: 1 (Schema), Phase 2 (UI)

## Moderate (5 pitfalls)

### 8. Strangler Fig Without Rollback Plan
- **Warning sign**: Feature flag toggled to Supabase, bug found, no way back
- **Prevention**: Per-module feature flags support instant rollback. Dual-write period before read-migration.
- **Phase**: 1 (Architecture)

### 9. PostgreSQL Index Blindness
- **Warning sign**: Firestore auto-indexes everything; PostgreSQL requires explicit indexes
- **Prevention**: Index `psychologist_id` on every table. Index foreign keys. Index date fields used in range queries.
- **Phase**: 1 (Schema), ongoing

### 10. Firebase Timestamp vs PostgreSQL TIMESTAMPTZ
- **Warning sign**: Timezone mismatches, comparison errors
- **Prevention**: Use `TIMESTAMPTZ` everywhere. Store UTC. Convert at display layer.
- **Phase**: 1 (Schema)

### 11. Dual-Write Consistency Drift
- **Warning sign**: Firestore and Supabase data diverge during dual-write period
- **Prevention**: Write Supabase first (source of truth), Firestore as fallback. Log mismatches.
- **Phase**: 2-3 (Feature migration)

### 12. Supabase Local vs Cloud Schema Drift
- **Warning sign**: Works locally, fails in cloud due to different PostgreSQL version or extensions
- **Prevention**: `supabase db diff` after every migration. Run `supabase db push` to sync.
- **Phase**: 1 (Setup), ongoing

## Minor (5 pitfalls)

### 13. admin.py Monolith Hindering Migration
- **Warning sign**: 3500+ lines, 114 functions — every change risks regression
- **Prevention**: Extract service classes per domain during migration. Don't refactor all at once.
- **Phase**: 1-4 (Progressive)

### 14. Bare `except Exception:` Swallowing Migration Errors
- **Warning sign**: 46+ occurrences in codebase — migration errors silently ignored
- **Prevention**: Specific exception handling in all new migration code. Add structured logging.
- **Phase**: 1 (All new code)

### 15. Evolution API WhatsApp Data Not Classified as LGPD Sensitive
- **Warning sign**: WhatsApp message content stored without data classification
- **Prevention**: Tag WhatsApp messages as `data_category: communication`. Apply retention policy.
- **Phase**: 3 (WhatsApp)

### 16. No Rate Limiting on API Endpoints
- **Warning sign**: ASAAS webhooks or patient endpoints could be DoS'd
- **Prevention**: Supabase Auth rate limits + FastAPI middleware rate limiter
- **Phase**: 1 (Setup)

### 17. AI Agents with Patient Data Without Consent
- **Warning sign**: AI processes patient data with no opt-in mechanism
- **Prevention**: Consent flags for AI processing. Separate AI from non-AI data paths.
- **Phase**: Post-MVP (When AI features are migrated)
