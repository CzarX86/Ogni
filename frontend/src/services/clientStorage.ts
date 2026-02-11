export const APP_STORAGE_KEYS = {
  devUser: 'psico_dev_user',
  assistantTasks: 'psico_ai_assistant_tasks_v1',
  whatsappPhonePrefill: 'psico_whatsapp_phone_prefill',
  lastAppointmentType: 'last_appointment_type',
  uiPreferences: 'psicosecretary-settings-v5',
  userPerspective: 'user_perspective',
} as const

type SessionEnvelope = {
  value: string
  expiresAt?: number
}

const isBrowser = () => typeof window !== 'undefined'

const parseEnvelope = (raw: string | null): SessionEnvelope | null => {
  if (!raw) return null
  try {
    const parsed = JSON.parse(raw)
    if (typeof parsed?.value === 'string') {
      return {
        value: parsed.value,
        expiresAt: typeof parsed?.expiresAt === 'number' ? parsed.expiresAt : undefined,
      }
    }
  } catch {
    // Legacy non-enveloped value.
    return { value: raw }
  }
  return null
}

export const getSessionValue = (key: string): string | null => {
  if (!isBrowser()) return null
  const envelope = parseEnvelope(window.sessionStorage.getItem(key))
  if (!envelope) return null
  if (typeof envelope.expiresAt === 'number' && envelope.expiresAt <= Date.now()) {
    window.sessionStorage.removeItem(key)
    return null
  }
  return envelope.value
}

export const setSessionValue = (key: string, value: string, ttlMs?: number) => {
  if (!isBrowser()) return
  const payload: SessionEnvelope = {
    value,
    expiresAt: typeof ttlMs === 'number' && ttlMs > 0 ? Date.now() + ttlMs : undefined,
  }
  window.sessionStorage.setItem(key, JSON.stringify(payload))
}

export const removeEverywhere = (key: string) => {
  if (!isBrowser()) return
  window.sessionStorage.removeItem(key)
  window.localStorage.removeItem(key)
}

export const migrateLocalToSession = (key: string, ttlMs?: number): string | null => {
  if (!isBrowser()) return null
  const sessionValue = getSessionValue(key)
  if (sessionValue) return sessionValue

  const legacy = window.localStorage.getItem(key)
  if (!legacy) return null
  setSessionValue(key, legacy, ttlMs)
  window.localStorage.removeItem(key)
  return legacy
}

const deleteSensitiveIndexedDbDatabases = async () => {
  if (!isBrowser()) return
  const indexedDbAny = window.indexedDB as IDBFactory & {
    databases?: () => Promise<Array<{ name?: string }>>
  }
  if (typeof indexedDbAny?.databases !== 'function') return

  try {
    const databases = await indexedDbAny.databases()
    for (const db of databases) {
      const name = String(db?.name || '')
      if (!name) continue
      const lowered = name.toLowerCase()
      const isSensitive =
        lowered.includes('firebase') ||
        lowered.includes('firestore') ||
        lowered.includes('workbox')
      if (!isSensitive) continue
      try {
        window.indexedDB.deleteDatabase(name)
      } catch {
        // Best effort.
      }
    }
  } catch {
    // Best effort.
  }
}

export const clearClientPersistence = async () => {
  if (!isBrowser()) return

  const keys = Object.values(APP_STORAGE_KEYS)
  for (const key of keys) {
    removeEverywhere(key)
  }

  try {
    if ('caches' in window) {
      const cacheKeys = await window.caches.keys()
      for (const cacheKey of cacheKeys) {
        const normalized = cacheKey.toLowerCase()
        const shouldDelete =
          normalized.includes('workbox') ||
          normalized.includes('api-cache') ||
          normalized.includes('image-cache') ||
          normalized.includes('rorsch') ||
          normalized.includes('psico')
        if (shouldDelete) {
          await window.caches.delete(cacheKey)
        }
      }
    }
  } catch {
    // Best effort.
  }

  await deleteSensitiveIndexedDbDatabases()
}
