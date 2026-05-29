# Deferred Items — Phase 3 Mensageria WhatsApp

## Frontend build failure (pre-existing)
- **Issue:** `vite build` fails on `OrbTest.vue` — unresolved import `firebase/firestore` (leftover from Firebase-to-Supabase migration).
- **Scope:** Out of phase scope. Unrelated to Phase 3 changes.
- **Suggested fix:** Either remove OrbTest.vue if unused, or stub the Firebase Firestore import.
