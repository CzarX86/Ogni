-- Migration 00033: Add archive reason and archive timestamp columns to patients
ALTER TABLE public.patients
  ADD COLUMN IF NOT EXISTS archived_at timestamptz,
  ADD COLUMN IF NOT EXISTS archive_reason text;
