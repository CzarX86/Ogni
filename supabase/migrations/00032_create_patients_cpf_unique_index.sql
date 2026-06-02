-- Migration 00032: Add tenant-isolated unique index for active patients' CPFs
-- Prevents duplicate CPFs for active patients under the same psychologist
-- Allows multiple NULL or empty CPFs

CREATE UNIQUE INDEX IF NOT EXISTS idx_patients_psychologist_cpf_unique
  ON public.patients(psychologist_id, cpf)
  WHERE (active = true AND cpf IS NOT NULL AND cpf != '');
