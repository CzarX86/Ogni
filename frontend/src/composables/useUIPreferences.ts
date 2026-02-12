import { ref, watch } from 'vue'
import { api } from '../services/api'
import { useDebounceFn } from '@vueuse/core'
import { APP_STORAGE_KEYS } from '@/services/clientStorage'

type UIDensity = 'compact' | 'comfortable' | 'spacious'
type UIPerspective = 'owner' | 'psychologist' | 'patient' | 'accountant'

type OrbFloatingEdge = 'left' | 'right'

type OrbFloatingDesktopPinned = {
  edge: OrbFloatingEdge
  offsetY: number
}

interface UIPreferences {
  themeMode: string
  orbStyle: 'liquid' | 'rorschach'
  orbPosition: 'navbar' | 'bottom-right'
  orbFloatingDesktop?: OrbFloatingDesktopPinned
  density: UIDensity
  sidebarCollapsed: boolean
  preferredPerspective?: UIPerspective
}

const STORAGE_KEY = APP_STORAGE_KEYS.uiPreferences
const STORAGE_VERSION = 1
const STORAGE_TTL_MS = 1000 * 60 * 60 * 24 * 30

type UIPreferencesEnvelope = {
  version: number
  value: UIPreferences
  writtenAt: number
  expiresAt: number
}

const getDefaults = (): UIPreferences => ({
  themeMode: 'soft-modern',
  orbStyle: 'liquid',
  orbPosition: 'navbar',
  density: 'comfortable',
  sidebarCollapsed: false,
  preferredPerspective: 'psychologist'
})

const normalizeDensity = (value: any): UIDensity => {
  if (value === 'compact') return 'compact'
  if (value === 'spacious') return 'spacious'
  return 'comfortable'
}

const normalizePreferences = (prefs: any): UIPreferences => {
  const defaults = getDefaults()
  const orbStyle = prefs?.orbStyle === 'rorschach' ? 'rorschach' : 'liquid'
  const orbPosition = prefs?.orbPosition === 'bottom-right' ? 'bottom-right' : 'navbar'
  const floatingRaw = prefs?.orbFloatingDesktop
  const floatingEdgeRaw = String(floatingRaw?.edge || '').trim().toLowerCase()
  const floatingEdge: OrbFloatingEdge | null = floatingEdgeRaw === 'left' || floatingEdgeRaw === 'right' ? floatingEdgeRaw : null
  const floatingOffsetY = Number(floatingRaw?.offsetY)
  const orbFloatingDesktop: OrbFloatingDesktopPinned | undefined =
    floatingEdge && Number.isFinite(floatingOffsetY) && floatingOffsetY >= 0 && floatingOffsetY <= 1
      ? { edge: floatingEdge, offsetY: floatingOffsetY }
      : undefined
  const perspectiveRaw = String(prefs?.preferredPerspective || defaults.preferredPerspective || 'psychologist').trim().toLowerCase()
  const preferredPerspective: UIPerspective =
    perspectiveRaw === 'owner' || perspectiveRaw === 'patient' || perspectiveRaw === 'accountant'
      ? perspectiveRaw
      : 'psychologist'

  return {
    themeMode: prefs?.themeMode || defaults.themeMode,
    orbStyle,
    orbPosition,
    orbFloatingDesktop,
    density: normalizeDensity(prefs?.density),
    sidebarCollapsed: Boolean(prefs?.sidebarCollapsed),
    preferredPerspective
  }
}

const parseStoredPreferences = (stored: string): UIPreferences | null => {
  const parsed = JSON.parse(stored)
  if (!parsed || typeof parsed !== 'object') return null

  const maybeEnvelope = parsed as Partial<UIPreferencesEnvelope>
  if (maybeEnvelope.value && typeof maybeEnvelope.expiresAt === 'number') {
    if (maybeEnvelope.expiresAt <= Date.now()) {
      localStorage.removeItem(STORAGE_KEY)
      return null
    }
    return normalizePreferences({ ...getDefaults(), ...(maybeEnvelope.value as UIPreferences) })
  }

  // Legacy format migration (plain UIPreferences JSON).
  const legacyNormalized = normalizePreferences({ ...getDefaults(), ...(parsed as UIPreferences) })
  saveToStorage(legacyNormalized)
  return legacyNormalized
}

const loadFromStorage = (): UIPreferences => {
  if (typeof window === 'undefined') return getDefaults()
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (stored) {
      const parsed = parseStoredPreferences(stored)
      if (parsed) return parsed
    }
  } catch (e) {
    console.error('Failed to load preferences:', e)
  }
  return getDefaults()
}

const saveToStorage = (prefs: UIPreferences) => {
  if (typeof window === 'undefined') return
  try {
    const now = Date.now()
    const envelope: UIPreferencesEnvelope = {
      version: STORAGE_VERSION,
      value: prefs,
      writtenAt: now,
      expiresAt: now + STORAGE_TTL_MS,
    }
    localStorage.setItem(STORAGE_KEY, JSON.stringify(envelope))
  } catch (e) {
    console.error('Failed to save preferences:', e)
  }
}

const applyDensityToDocument = (density: UIDensity) => {
  if (typeof document === 'undefined') return
  document.documentElement.setAttribute('data-ui-density', density)
}

const currentPerspectiveBucket = ref<UIPerspective>('psychologist')
let fetchSequence = 0

// Singleton reactive state - initialized once
const state = ref<UIPreferences>(loadFromStorage())
applyDensityToDocument(state.value.density)
// Flag to prevent looping
const isFetching = ref(false)

// Fetch from backend
const fetchPreferences = async (perspective?: UIPerspective) => {
  const requestId = ++fetchSequence
  try {
    isFetching.value = true
    const targetPerspective = (perspective || state.value.preferredPerspective || 'psychologist') as UIPerspective
    const response: any = await api.get('/psychologists/ui-preferences', {
      params: { perspective: targetPerspective }
    })
    if (requestId !== fetchSequence) return
    if (response?.ui) {
      const merged = normalizePreferences({ ...getDefaults(), ...response.ui })
      merged.preferredPerspective = targetPerspective
      state.value = merged 
      saveToStorage(merged)
      applyDensityToDocument(merged.density)
      currentPerspectiveBucket.value = targetPerspective
      console.log('[useUIPreferences] Loaded from backend:', merged)
      return
    }

    // Backward compatibility fallback
    const legacyResponse: any = await api.get('/psychologists/settings')
    if (requestId !== fetchSequence) return
    if (legacyResponse?.ui) {
      const merged = normalizePreferences({ ...getDefaults(), ...legacyResponse.ui })
      merged.preferredPerspective = targetPerspective
      state.value = merged
      saveToStorage(merged)
      applyDensityToDocument(merged.density)
      currentPerspectiveBucket.value = targetPerspective
      console.log('[useUIPreferences] Loaded from legacy backend settings:', merged)
    }
  } catch (error) {
    console.warn('[useUIPreferences] Failed to fetch settings from backend:', error)
  } finally {
    // Small delay to let watchers fire and be ignored.
    if (requestId === fetchSequence) {
      setTimeout(() => { isFetching.value = false }, 100)
    }
  }
}

// Save to backend (Debounced)
const saveToBackend = useDebounceFn(async (prefs: UIPreferences) => {
  try {
    const bucket = (currentPerspectiveBucket.value || prefs.preferredPerspective || 'psychologist') as UIPerspective
    await api.post(`/psychologists/ui-preferences?perspective=${encodeURIComponent(bucket)}`, { ui: prefs })
    console.log('[useUIPreferences] Synced to backend')
  } catch (error) {
    console.error('[useUIPreferences] Failed to sync to backend:', error)
  }
}, 2000)

const savePreferencesNow = async () => {
  try {
    const bucket = (currentPerspectiveBucket.value || state.value.preferredPerspective || 'psychologist') as UIPerspective
    await api.post(`/psychologists/ui-preferences?perspective=${encodeURIComponent(bucket)}`, { ui: state.value })
  } catch (error) {
    console.error('[useUIPreferences] Failed to force sync preferences:', error)
    throw error
  }
}

// Auto-save on any change
watch(state, (newVal) => {
  applyDensityToDocument(newVal.density)
  saveToStorage(newVal)
  if (!isFetching.value) {
    saveToBackend(newVal)
  }
}, { deep: true })

export const useUIPreferences = () => {
  const setOrbStyle = (val: 'liquid' | 'rorschach') => {
    state.value.orbStyle = val
    console.log('[useUIPreferences] Orb style set to:', val)
  }

  const setOrbPosition = (val: 'navbar' | 'bottom-right') => {
    state.value.orbPosition = val
    console.log('[useUIPreferences] Orb position set to:', val)
  }

  const setDensity = (val: UIDensity) => {
    state.value.density = val
    console.log('[useUIPreferences] Density set to:', val)
  }

  const setOrbFloatingDesktopPinned = (pinned: OrbFloatingDesktopPinned | null) => {
    if (!pinned) {
      delete (state.value as UIPreferences).orbFloatingDesktop
      return
    }
    state.value.orbFloatingDesktop = pinned
  }

  const setPerspectiveBucket = (perspective: UIPerspective) => {
    currentPerspectiveBucket.value = perspective
  }

  return {
    preferences: state,
    setOrbStyle,
    setOrbPosition,
    setOrbFloatingDesktopPinned,
    setDensity,
    fetchPreferences,
    savePreferencesNow,
    setPerspectiveBucket,
  }
}
