---
plan: 04-01
phase: 04-migracao-funcionalidades-existentes
status: complete
commits:
  - 142ae112 feat(04-01): create all 6 migration SQL files (00012-00017)
  - feee9711 feat(04-01): add embedding service with generate_embedding and flatten_note_body
---

## Summary

Created all Phase 4 database schema migrations and the embedding generation service.

### What was built

**Task 1 — Migration SQL files (00012-00017):**
- `00012_create_clinical_notes.sql`: pgvector extension + clinical_notes table (JSONB body, vector(1536) embedding) + match_clinical_notes() RPC function for semantic search + RLS
- `00013_create_supervision_tables.sql`: supervision_profiles, supervision_requests, supervision_sessions, supervision_events + clinic_notifications + RLS
- `00014_create_admin_system_tables.sql`: billing_matrix, ai_pricing, prompt_definitions, prompt_overrides, prompt_model_overrides, feature_grants, ai_tool_calls, onboarding_faq, orb_branding, accountant_profiles, accountant_leads, accountant_links + RLS
- `00015_create_ai_infrastructure_tables.sql`: ai_pre_reports, ai_daily_runs, ai_usage_logs, ai_status + RLS
- `00016_create_patient_follow_ups.sql`: patient_follow_ups table for dynamic clinical trackers (SUP-02) + RLS
- `00017_create_notifications.sql`: clinic_notifications table + RLS

**Task 2 — Embedding service:**
- `backend/app/services/embedding_service.py`: generate_embedding() using OpenAI text-embedding-3-small (1536 dims), flatten_note_body() for deterministic note-to-text conversion
- `backend/app/services/__init__.py`: exports generate_embedding and flatten_note_body

### Key Files Created

| File | Purpose |
|------|---------|
| supabase/migrations/00012_create_clinical_notes.sql | pgvector + clinical_notes + match_clinical_notes RPC |
| supabase/migrations/00013_create_supervision_tables.sql | 4 supervision tables + clinic_notifications |
| supabase/migrations/00014_create_admin_system_tables.sql | 11 admin system tables |
| supabase/migrations/00015_create_ai_infrastructure_tables.sql | 4 AI infrastructure tables |
| supabase/migrations/00016_create_patient_follow_ups.sql | Patient follow-ups tracker |
| supabase/migrations/00017_create_notifications.sql | Clinic notifications |
| backend/app/services/embedding_service.py | OpenAI embedding generation |

### Deviations

None.

### Self-Check: PASSED
