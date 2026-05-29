# Plan 04-04 Summary: Clinical Notes + pgvector Migration

## Objective

Migrate clinical notes and AI clinical features from Firebase to Supabase with pgvector semantic search.

## Tasks Completed

### Task 1: Clinical Notes API + Pipeline Migration

**Files modified:**
- `backend/app/models/schemas.py` — Added ClinicalNote, ClinicalNoteCreate, ClinicalNoteUpdate, ClinicalNoteSearchResult models
- `backend/app/services/pre_consultation_pipeline.py` — All firebase_service calls replaced with supabase-py. Touched 8 collections: clinical_notes, appointments, ai_pre_reports, ai_daily_runs, ai_usage_logs, clinic_notifications, psychologists, patients
- `backend/app/api/clinical_ai.py` — firebase_service.get() calls replaced with supabase-py queries for appointments/patients
- `backend/app/api/patients.py` — Existing evolution_notes routes migrated to clinical_notes table. Added CRUD: list, create, search (pgvector), get, update, delete. Search endpoint enriches results with patient names.

### Task 2: Records.vue Semantic Search

**Files created/modified:**
- `frontend/src/composables/useRecords.ts` (new) — Composable with debouncedSearch (300ms), fetchAllNotes, clearSearch, loading/error states
- `frontend/src/views/Records.vue` — Rewritten with pgvector search integration, empty states, relevance chips, pt-BR copy per UI-SPEC

## Verification

- [x] pre_consultation_pipeline.py: 0 firebase_service refs
- [x] clinical_ai.py: 0 firebase_service refs
- [x] get_supabase_client imported in all modified backend files
- [x] generate_embedding call in CREATE route
- [x] match_clinical_notes RPC call in SEARCH route
- [x] Records.vue: Buscar em notas clinicas, Nenhuma nota encontrada, relevante, line-clamp-3, aria-label all present
- [x] All commits within worktree-agent-* namespace
- [x] No modifications to STATE.md or ROADMAP.md
