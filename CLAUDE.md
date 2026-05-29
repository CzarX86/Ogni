# Ogni

Sistema de gestão para psicólogas clínicas com Supabase. Em migração de Firebase/Firestore para Supabase.

## GSD Workflow

This project uses GSD (Get Shit Done) for structured development.

### Active Phase

**Fase 1: Fundação Supabase + Auth + Inventário**

See `.planning/ROADMAP.md` for full phase breakdown.
See `.planning/STATE.md` for current state.

### Key Commands

- `/gsd:discuss-phase 1` — Discuss and plan next phase
- `/gsd:plan-phase 1` — Create execution plan for phase
- `/gsd:progress` — Check overall project progress
- `/gsd:settings` — Update workflow preferences

### Tech Stack

- **Backend:** Python 3.10+ / FastAPI / supabase-py
- **Frontend:** Vue 3.5 / TypeScript / Vite / @supabase/supabase-js
- **Platform:** Supabase (Auth, PostgreSQL, Storage, Realtime)
- **Payments:** ASAAS
- **WhatsApp:** Evolution API

### Development

- Supabase local via CLI + Docker
- Mock auth for development
- RLS on all tables, no exceptions

## Coding Style

Follow `andrej-karpathy-skills:karpathy-guidelines` skill — invoke on every session.
