-- Migration 00010: Schema evolution for Phase 2
-- Adds start_time/end_time TIMESTAMPTZ to appointments with EXCLUDE constraint
-- Adds ASAAS and package-tracking columns to financial_records
-- Idempotent: safe to run multiple times

-- ============================================================
-- 1. Enable btree_gist extension (required for EXCLUDE constraint)
-- ============================================================

CREATE EXTENSION IF NOT EXISTS btree_gist;

-- ============================================================
-- 2. Add TIMESTAMPTZ columns to appointments
-- ============================================================

ALTER TABLE public.appointments
  ADD COLUMN IF NOT EXISTS start_time TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS end_time TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS asaas_payment_id TEXT;

-- ============================================================
-- 3. Backfill start_time and end_time from old columns
-- ============================================================

DO $$
BEGIN
  IF EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = 'appointments'
      AND column_name = 'date'
  ) THEN
    UPDATE public.appointments
    SET
      start_time = (date + COALESCE(time, '00:00'::TIME))::TIMESTAMPTZ,
      end_time = (
        (date + COALESCE(time, '00:00'::TIME))
        + (COALESCE(duration_minutes, 50) || ' minutes')::INTERVAL
      )::TIMESTAMPTZ
    WHERE start_time IS NULL
      AND date IS NOT NULL;
  END IF;
END;
$$;

-- ============================================================
-- 4. Make columns NOT NULL
-- ============================================================

ALTER TABLE public.appointments
  ALTER COLUMN start_time SET NOT NULL,
  ALTER COLUMN end_time SET NOT NULL;

-- ============================================================
-- 5. EXCLUDE constraint for double-booking prevention (atomic)
--    Prevents overlapping appointments for the same psychologist
--    except for cancelled appointments
-- ============================================================

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conname = 'no_double_booking'
      AND conrelid = 'public.appointments'::regclass
  ) THEN
    ALTER TABLE public.appointments
      ADD CONSTRAINT no_double_booking
      EXCLUDE USING gist (
        psychologist_id WITH =,
        tstzrange(start_time, end_time, '[)') WITH &&
      )
      WHERE (status != 'cancelado');
  END IF;
END;
$$;

-- ============================================================
-- 6. Drop old columns replaced by start_time/end_time
-- ============================================================

ALTER TABLE public.appointments
  DROP COLUMN IF EXISTS date,
  DROP COLUMN IF EXISTS time,
  DROP COLUMN IF EXISTS duration_minutes;

-- ============================================================
-- 7. Create/update indexes for calendar queries
-- ============================================================

DROP INDEX IF EXISTS idx_appointments_date;

CREATE INDEX IF NOT EXISTS idx_appointments_start_time
  ON public.appointments(start_time);

CREATE INDEX IF NOT EXISTS idx_appointments_end_time
  ON public.appointments(end_time);

CREATE INDEX IF NOT EXISTS idx_appointments_psychologist_date
  ON public.appointments(psychologist_id, start_time);

-- ============================================================
-- 8. Add financial_records columns for ASAAS and package-tracking
-- ============================================================

ALTER TABLE public.financial_records
  ADD COLUMN IF NOT EXISTS asaas_id TEXT,
  ADD COLUMN IF NOT EXISTS appointment_id UUID
    REFERENCES public.appointments(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS package_month TEXT,
  ADD COLUMN IF NOT EXISTS included_sessions INTEGER,
  ADD COLUMN IF NOT EXISTS notes TEXT;
