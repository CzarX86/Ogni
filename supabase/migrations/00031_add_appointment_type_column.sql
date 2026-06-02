-- Migration 00031: Add type column to public.appointments
-- Requirements: Align appointments table with Appointment pydantic schema which uses 'type' for "Presencial" vs "Online"

ALTER TABLE public.appointments
  ADD COLUMN IF NOT EXISTS type text DEFAULT 'Presencial';
