---
status: resolved
trigger: "500 Internal Server error on GET /psychologists/me and GET /psychologists/me/assistant-tasks with CORS errors"
created: 2026-06-02
updated: 2026-06-02
---

# Debug Session: cors-500-schema-cache

## Symptoms
- `GET /psychologists/me` fails with 500 error
- `GET /psychologists/me/assistant-tasks` fails with 500 error
- Both are returning CORS errors on the frontend because the backend crashes internally.

## Root Cause
Despite the symptoms being identical to a past Pydantic `ValidationError` issue, the root cause this time is an **Outdated PostgREST Schema Cache (PGRST204 & PGRST205)** in Supabase.
1. When `/me/assistant-tasks` is called, Supabase returns: `Could not find the table 'public.assistant_task_snapshots' in the schema cache (PGRST205)`.
2. When `/me` is called, it attempts to sync avatar fields and Supabase returns: `Could not find the 'avatar_custom_url' column of 'psychologists' in the schema cache (PGRST204)`.

## Fix
Reload the schema cache in Supabase.
- Run `NOTIFY pgrst, 'reload schema';` in the Supabase SQL editor.
- Or, if running locally via docker, restart the supabase instance (`supabase stop && supabase start`).
