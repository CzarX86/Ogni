# Plan 04-03 Summary: Finance Core Migration

## Objective
Migrate Firebase/Firestore data access layer to Supabase/PostgreSQL in three service files and one Vue component. All firebase_service references eliminated.

## Tasks Completed

### Task 1: finance.py Data Layer (backend/app/api/finance.py)
- **277 insertions, 118 deletions**
- Replaced all 22+ `firebase_service` call sites with `supabase-py` equivalents
- Added ~100 lines of PG-to-model adaptor functions (`_pg_financial_record`, `_pg_recurring_expense`, `_pg_patient_balance`, `_pg_appointment`, `_pg_financial_insert`, `_pg_recurring_expense_insert`, `_pg_patient_balance_insert`, `_pg_patient_balance_update`, `_pg_frequency`)
- Key pattern: `firebase_service.list()` → `supabase.table().select("*").eq("psychologist_id", pid).execute()`
- Month closures: `firebase_service.db.collection().document(id).set(data, merge=True)` → `supabase.table().upsert(data, on_conflict="id").execute()`
- **Metrics**: 0`firebase_service`, 27`get_supabase_client`, 2061 lines total

### Task 2: billing_catalog.py + mock_payments.py (backend/app/services/)
- **billing_catalog.py**: `firebase_service.db.collection().stream()` → `supabase.table().select("*").execute()`. `_matrix_doc_to_payload` now accepts dict (not Firestore DocumentSnapshot). 0`firebase_service`, 2`get_supabase_client`.
- **mock_payments.py**: 4 function bodies replaced with supabase-py, all try/except for missing-table resilience. `upsert(payload, on_conflict="id")` with insert fallback. 0`firebase_service`, 5`get_supabase_client`.

### Task 3: Finance.vue UX States (frontend/src/views/Finance.vue)
- **39 insertions, 12 deletions**
- CTA button: "Nova linha" → "Nova Despesa"
- Empty state: "Nenhuma despesa configurada." → heading + body copy with "Adicione despesas como aluguel..."
- Delete confirmation: "Deseja excluir..." → "Tem certeza que deseja excluir esta despesa recorrente?"
- Error toast via vue-sonner: "Erro ao salvar despesa. Tente novamente." on save failure
- Fallback toast: "Algo deu errado. Tente novamente ou contate o suporte se o problema persistir."
- Loading skeleton: 5 rows with `animate-pulse` placeholders while expenses load
- Error state: red border (`!border-red-400`) on description Input when save fails; clears on edit
- Row spacing: `py-1.5` → `py-2` on all TableCells
- Added `isLoadingExpenses`, `fieldErrors`, `setFieldError`, `clearFieldError` refs/helpers

## Files Modified
- `backend/app/api/finance.py`
- `backend/app/services/billing_catalog.py`
- `backend/app/services/mock_payments.py`
- `frontend/src/views/Finance.vue`

## Commits
1. `a92a2b17` — feat(phase-4): migrate finance.py data layer from firebase_service to supabase-py
2. `64b5a9ac` — feat(phase-4): migrate billing_catalog.py and mock_payments.py to supabase-py
3. `5f0e9425` — feat(phase-4): update Finance.vue with proper UX states per UI-SPEC

## Acceptance Criteria
- All 3 tasks committed atomically: **PASS**
- 0`firebase_service` references across all modified files: **PASS**
- `get_supabase_client()` at function level (not module level): **PASS**
- Tenant isolation via `.eq("psychologist_id", pid)` on every query: **PASS** (except billing_matrix which is global)
- PG-to-model adaptor pattern for schema mismatches: **PASS**
- UI-SPEC copy matches exactly: **PASS**
- Error toast on save failure: **PASS**
- Fallback error toast on load failure: **PASS**
