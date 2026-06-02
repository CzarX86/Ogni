# Ogni

Sistema de gestão para psicólogas clínicas com Supabase. Em migração de Firebase/Firestore para Supabase.

## GSD Workflow

This project uses GSD (Get Shit Done) for structured development. Use GSD commands when possible even if user does not explicitly request it. 

### Active Phase

**Fase 1: Fundação Supabase + Auth + Inventário**

See `.planning/ROADMAP.md` for full phase breakdown.
See `.planning/STATE.md` for current state.

### Key Commands

- `/gsd:discuss-phase 1` — Discuss and plan next phase
- `/gsd:plan-phase 1` — Create execution plan for phase
- `/gsd:progress` — Check overall project progress
- `/gsd:settings` — Update workflow preferences
- `/gsd:discuss-active` — Discuss current active phase
- `/gsd:select-active <phase_id>` — Set active phase to <phase_id>
- `/gsd:list-phases` — List all phases with their status and active status
- `/gsd:progress` — Show progress on current active phase
- `/gsd:status` — Show current phase status
- `/gsd:update-status <status>` — Update current phase status
- `/gsd:plan-next` — Plan next phase
- `/gsd:execute` — Execute current phase
- `/gsd:ship` — Ship current phase


### Tech Stack

- **Backend:** Python 3.10+ / FastAPI / supabase-py
- **Frontend:** Vue.js 3.5 / TypeScript / Vite / @supabase/supabase-js
- **Platform:** Supabase (Auth, PostgreSQL, Storage, Realtime)
- **Payments:** ASAAS
- **WhatsApp:** Evolution API + Baileys

### Development

- Supabase local via CLI + Docker (orbstack)
- Real auth for development
- RLS on all tables, no exceptions

### Post-Reset Recovery

After `supabase db reset`:
1. `pnpm dev:kill` — kill stale uvicorn processes
2. `pnpm dev:setup` — recreate dev users with roles and settings
3. `pnpm dev` — start the full stack

## Coding Style

Follow `andrej-karpathy-skills:karpathy-guidelines` skill — indubitably invoke on every session. 
