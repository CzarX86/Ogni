-- Migration 00036: RPC for atomic patient schedule sync on update
-- Replaces Python _sync_patient_default_schedule with atomic Postgres transaction
-- Handles: old schedule deletion, discharge-based deletion, new schedule creation with conflict detection

CREATE OR REPLACE FUNCTION public.sync_patient_schedule(
  p_patient_id UUID,
  p_old_default_appointment JSONB,
  p_new_default_appointment JSONB,
  p_discharge_date TEXT,
  p_psychologist_id UUID
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER SET search_path = ''
AS $$
DECLARE
  v_now TIMESTAMPTZ := now();
  v_duration INT := 50;
  v_discharge_dt TIMESTAMPTZ;
  v_old_dow INT;
  v_old_time TEXT;
  v_down_time_t TIME;
  v_new_dow INT;
  v_new_time_str TEXT;
  v_start_h INT;
  v_start_m INT;
  v_days_ahead INT;
  v_week INT;
  v_target_start TIMESTAMPTZ;
  v_target_end TIMESTAMPTZ;
  v_slots JSONB := '[]'::JSONB;
  v_slot JSONB;
  v_conflict RECORD;
  v_conflicts JSONB := '[]'::JSONB;
  v_appointment_id UUID;
  v_appointments_created INT := 0;
  v_appointments_deleted INT := 0;
  v_schedule_changed BOOLEAN := false;
BEGIN
  -- Security: caller must match psychologist_id
  IF auth.uid() != p_psychologist_id THEN
    RAISE EXCEPTION 'Unauthorized: psychologist_id does not match auth.uid()';
  END IF;

  -- Get consultation duration from psychologist settings
  SELECT COALESCE(
    (settings->>'consultation_duration_minutes')::INT,
    50
  ) INTO v_duration
  FROM public.psychologists
  WHERE id = p_psychologist_id;

  -- Determine if schedule changed
  v_schedule_changed := p_new_default_appointment IS DISTINCT FROM p_old_default_appointment;

  -- ============================================================
  -- Phase A: Pre-compute new slots (before any deletion, so we can fail fast on conflicts)
  -- ============================================================
  IF p_new_default_appointment IS NOT NULL
     AND v_schedule_changed
     AND p_new_default_appointment ? 'day_of_week'
     AND p_new_default_appointment ? 'time'
     AND (p_new_default_appointment->>'day_of_week') IS NOT NULL
     AND (p_new_default_appointment->>'time') IS NOT NULL THEN

    v_new_dow := (p_new_default_appointment->>'day_of_week')::INT;
    v_new_time_str := p_new_default_appointment->>'time';
    v_start_h := (SPLIT_PART(v_new_time_str, ':', 1))::INT;
    v_start_m := (SPLIT_PART(v_new_time_str, ':', 2))::INT;

    -- Parse discharge date if provided
    IF p_discharge_date IS NOT NULL AND p_discharge_date != '' THEN
      BEGIN
        v_discharge_dt := (p_discharge_date || 'T23:59:59Z')::TIMESTAMPTZ;
      EXCEPTION WHEN OTHERS THEN
        v_discharge_dt := NULL;
      END;
    END IF;

    FOR v_week IN 0..3 LOOP
      v_days_ahead := v_new_dow - EXTRACT(ISODOW FROM v_now)::INT;
      IF v_days_ahead < 0 THEN
        v_days_ahead := v_days_ahead + 7;
      END IF;
      v_days_ahead := v_days_ahead + (v_week * 7);

      v_target_start := date_trunc('day', v_now)
                        + (v_days_ahead || ' days')::INTERVAL
                        + (v_start_h || ' hours')::INTERVAL
                        + (v_start_m || ' minutes')::INTERVAL;
      v_target_end := v_target_start + (v_duration || ' minutes')::INTERVAL;

      -- Skip if after discharge date
      CONTINUE WHEN v_discharge_dt IS NOT NULL AND v_target_start > v_discharge_dt;

      v_slots := v_slots || jsonb_build_object(
        'start_time', v_target_start,
        'end_time', v_target_end
      );
    END LOOP;
  END IF;

  -- ============================================================
  -- Phase B: Pre-check ALL new slots for conflicts
  -- ============================================================
  IF jsonb_array_length(v_slots) > 0 THEN
    FOR v_slot IN SELECT * FROM jsonb_array_elements(v_slots)
    LOOP
      v_target_start := (v_slot->>'start_time')::TIMESTAMPTZ;
      v_target_end := (v_slot->>'end_time')::TIMESTAMPTZ;

      FOR v_conflict IN
        SELECT a.id, a.start_time, a.end_time, p.name AS patient_name
        FROM public.appointments a
        JOIN public.patients p ON p.id = a.patient_id
        WHERE a.psychologist_id = p_psychologist_id
          AND a.status != 'cancelado'
          AND a.patient_id != p_patient_id  -- exclude same patient (their old slots will be deleted)
          AND a.start_time < v_target_end
          AND a.end_time > v_target_start
      LOOP
        v_conflicts := v_conflicts || jsonb_build_object(
          'appointment_id', v_conflict.id,
          'start_time', v_conflict.start_time,
          'end_time', v_conflict.end_time,
          'patient_name', v_conflict.patient_name
        );
      END LOOP;
    END LOOP;

    -- If conflicts found, raise exception (rolls back entire transaction)
    IF jsonb_array_length(v_conflicts) > 0 THEN
      RAISE EXCEPTION 'SCHEDULE_CONFLICT: %', v_conflicts::TEXT;
    END IF;
  END IF;

  -- ============================================================
  -- Phase C: Delete old schedule appointments (only if schedule changed)
  -- ============================================================
  IF v_schedule_changed
     AND p_old_default_appointment IS NOT NULL
     AND p_old_default_appointment ? 'day_of_week'
     AND p_old_default_appointment ? 'time'
     AND (p_old_default_appointment->>'day_of_week') IS NOT NULL
     AND (p_old_default_appointment->>'time') IS NOT NULL THEN

    v_old_dow := (p_old_default_appointment->>'day_of_week')::INT;
    v_old_time := p_old_default_appointment->>'time';
    v_down_time_t := (v_old_time)::TIME;

    WITH deleted AS (
      DELETE FROM public.appointments
      WHERE patient_id = p_patient_id
        AND psychologist_id = p_psychologist_id
        AND start_time > v_now
        AND EXTRACT(ISODOW FROM start_time) = v_old_dow
        AND start_time::TIME = v_down_time_t
      RETURNING id
    )
    SELECT COUNT(*) INTO v_appointments_deleted FROM deleted;
  END IF;

  -- ============================================================
  -- Phase D: Delete appointments after discharge date
  -- ============================================================
  IF p_discharge_date IS NOT NULL AND p_discharge_date != '' THEN
    BEGIN
      v_discharge_dt := (p_discharge_date || 'T23:59:59Z')::TIMESTAMPTZ;
      WITH deleted AS (
        DELETE FROM public.appointments
        WHERE patient_id = p_patient_id
          AND psychologist_id = p_psychologist_id
          AND start_time > v_discharge_dt
        RETURNING id
      )
      SELECT COUNT(*) INTO v_appointments_deleted FROM deleted;
    EXCEPTION WHEN OTHERS THEN
      -- Invalid date format: skip silently
    END;
  END IF;

  -- ============================================================
  -- Phase E: Insert new appointments
  -- ============================================================
  IF jsonb_array_length(v_slots) > 0 THEN
    FOR v_slot IN SELECT * FROM jsonb_array_elements(v_slots)
    LOOP
      v_target_start := (v_slot->>'start_time')::TIMESTAMPTZ;
      v_target_end := (v_slot->>'end_time')::TIMESTAMPTZ;

      -- Skip if exact duplicate exists (dedup safety)
      PERFORM 1 FROM public.appointments
      WHERE psychologist_id = p_psychologist_id
        AND start_time = v_target_start;

      IF NOT FOUND THEN
        v_appointment_id := gen_random_uuid();
        INSERT INTO public.appointments (
          id, psychologist_id, patient_id,
          start_time, end_time, status, type
        ) VALUES (
          v_appointment_id, p_psychologist_id, p_patient_id,
          v_target_start, v_target_end, 'agendado', 'Presencial'
        );
        v_appointments_created := v_appointments_created + 1;
      END IF;
    END LOOP;
  END IF;

  -- ============================================================
  -- Return result
  -- ============================================================
  RETURN jsonb_build_object(
    'patient_id', p_patient_id,
    'appointments_created', v_appointments_created,
    'appointments_deleted', v_appointments_deleted
  );
END;
$$;

-- Grant execute to authenticated users
GRANT EXECUTE ON FUNCTION public.sync_patient_schedule(UUID, JSONB, JSONB, TEXT, UUID) TO authenticated;
