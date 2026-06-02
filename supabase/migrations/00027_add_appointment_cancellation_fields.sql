-- Migration 00027: Add cancellation metadata fields to appointments
-- Adds columns cancelled_by, cancelled_at, and is_justified to appointments table

ALTER TABLE public.appointments
  ADD COLUMN IF NOT EXISTS cancelled_by TEXT,
  ADD COLUMN IF NOT EXISTS cancelled_at TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS is_justified BOOLEAN DEFAULT FALSE;
