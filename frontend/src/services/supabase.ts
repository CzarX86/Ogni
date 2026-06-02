import { createClient } from '@supabase/supabase-js'

function resolveSupabaseUrl(): string {
  // In development, always resolve dynamically from the current page hostname
  // so the app works when accessed from other devices on the local network.
  // VITE_SUPABASE_URL in .env is ignored in dev — it only takes effect in production builds.
  if (import.meta.env.DEV && typeof window !== 'undefined') {
    const hostname = window.location.hostname
    return `${window.location.protocol}//${hostname}:54321`
  }
  if (import.meta.env.VITE_SUPABASE_URL) {
    return import.meta.env.VITE_SUPABASE_URL
  }
  return 'http://127.0.0.1:54321'
}

const supabaseUrl = resolveSupabaseUrl()
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY || ''

export const supabase = createClient(supabaseUrl, supabaseAnonKey)
