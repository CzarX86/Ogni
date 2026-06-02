-- Migration 00023: Add avatar columns to psychologists table
-- Supports avatar upload from different sources (upload, whatsapp, email)

alter table public.psychologists
  add column if not exists avatar_source text,
  add column if not exists avatar_custom_url text,
  add column if not exists avatar_whatsapp_url text,
  add column if not exists avatar_email_url text;

comment on column public.psychologists.avatar_source is 'Source of avatar: upload, whatsapp, email, or url';
comment on column public.psychologists.avatar_custom_url is 'Custom avatar URL from manual upload';
comment on column public.psychologists.avatar_whatsapp_url is 'Avatar URL sourced from WhatsApp profile';
comment on column public.psychologists.avatar_email_url is 'Avatar URL sourced from email provider (Gravatar)';
