# Summary — Plano 02-01: Schema Evolution + Dependency Installation

**Phase:** 2-mvp-core-agenda-cobranca
**Plan:** 01
**Status:** Complete
**Date:** 2026-05-20

## Artifacts Produced

| Artifact | Path | Status |
|----------|------|--------|
| Migration 00010 | `supabase/migrations/00010_alter_appointments_add_timerange.sql` | Created (107 lines) |
| tenacity 9.1.4 | `backend/.venv`, `backend/pyproject.toml` | Installed |
| @fullcalendar/* 6.1.20 | `frontend/package.json` | Installed (5 packages) |

## Schema Changes

### appointments
- `start_time` TIMESTAMPTZ NOT NULL — added
- `end_time` TIMESTAMPTZ NOT NULL — added
- `asaas_payment_id` TEXT — added (for ASAAS integration per D-14)
- `date`, `time`, `duration_minutes` — dropped (replaced by start_time/end_time)
- EXCLUDE constraint `no_double_booking` — prevents overlapping appointments for same psychologist
- New indexes: `idx_appointments_start_time`, `idx_appointments_end_time`, `idx_appointments_psychologist_date`
- Old index `idx_appointments_date` — dropped

### financial_records
- `asaas_id` TEXT — added (ASAAS payment ID)
- `appointment_id` UUID FK — added (references appointments)
- `package_month` TEXT — added (e.g. "2026-05" for package tracking per D-13)
- `included_sessions` INTEGER — added (sessions included in package per D-13)
- `notes` TEXT — added

## Package Versions

| Package | Version | Environment |
|---------|---------|-------------|
| tenacity | 9.1.4 | backend/.venv |
| @fullcalendar/core | ^6.1.20 | frontend |
| @fullcalendar/vue3 | ^6.1.20 | frontend |
| @fullcalendar/daygrid | ^6.1.20 | frontend |
| @fullcalendar/timegrid | ^6.1.20 | frontend |
| @fullcalendar/interaction | ^6.1.20 | frontend |

## Verifications

| Check | Result |
|-------|--------|
| `supabase db reset` applies cleanly | Pass (2 consecutive resets) |
| Migration idempotent | Pass (safe to run multiple times) |
| EXCLUDE constraint `no_double_booking` exists | Pass |
| `tenacity` importable | Pass |
| All 5 `@fullcalendar/*` in package.json | Pass |

## Notes

- Poetry não disponível no sistema — `tenacity` instalado via pip no `.venv` e adicionado manualmente ao `pyproject.toml`. O `poetry.lock` não foi atualizado.
- `supabase-py` ausente do pip freeze e poetry.lock apesar de importado no código. Não instalado neste plano (fora do escopo). Verificar antes do Plano 02-02.
- Frontend: `pnpm-workspace.yaml` continuava não rastreado antes deste plano. Agora faz parte dos arquivos modificados.
- Projeto `metodoreal` parado para liberar porta 54322. Se necessário, reconfigurar portas para evitar conflito.
