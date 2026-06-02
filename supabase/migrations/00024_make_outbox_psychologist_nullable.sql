-- Allow whatsapp_outbox rows without psychologist_id for auth OTP messages
-- where the user has not logged in yet (no psychologist context available).
alter table public.whatsapp_outbox
  alter column psychologist_id drop not null;
