import { ref, watch } from 'vue'
import { api } from '../services/api'
import { useDebounceFn } from '@vueuse/core'

type UIDensity = 'compact' | 'comfortable' | 'spacious'

interface UIPreferences {
  themeMode: string
  orbStyle: 'liquid' | 'rorschach'
  orbPosition: 'navbar' | 'bottom-right'
  density: UIDensity
  sidebarCollapsed: boolean
  preferredPerspective?: string
}

const STORAGE_KEY = 'psicosecretary-settings-v5'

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
  return {
    themeMode: prefs?.themeMode || defaults.themeMode,
    orbStyle,
    orbPosition,
    density: normalizeDensity(prefs?.density),
    sidebarCollapsed: Boolean(prefs?.sidebarCollapsed),
    preferredPerspective: prefs?.preferredPerspective || defaults.preferredPerspective
  }
}

const loadFromStorage = (): UIPreferences => {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (stored) {
      return normalizePreferences({ ...getDefaults(), ...JSON.parse(stored) })
    }
  } catch (e) {
    console.error('Failed to load preferences:', e)
  }
  return getDefaults()
}

const saveToStorage = (prefs: UIPreferences) => {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs))
  } catch (e) {
    console.error('Failed to save preferences:', e)
  }
}

const applyDensityToDocument = (density: UIDensity) => {
  if (typeof document === 'undefined') return
  document.documentElement.setAttribute('data-ui-density', density)
}

// Singleton reactive state - initialized once
const state = ref<UIPreferences>(loadFromStorage())
applyDensityToDocument(state.value.density)
// Flag to prevent looping
const isFetching = ref(false)

// Fetch from backend
const fetchPreferences = async () => {
  try {
    isFetching.value = true
    const response: any = await api.get('/psychologists/settings')
    if (response?.ui) {
      // Merge with defaults to ensure all fields exist
      const merged = normalizePreferences({ ...getDefaults(), ...response.ui })
      state.value = merged 
      saveToStorage(merged)
      applyDensityToDocument(merged.density)
      console.log('[useUIPreferences] Loaded from backend:', merged)
    }
  } catch (error) {
    console.warn('[useUIPreferences] Failed to fetch settings from backend:', error)
  } finally {
    // Small delay to let watchers fire and be ignored
    setTimeout(() => { isFetching.value = false }, 100)
  }
}

// Save to backend (Debounced)
const saveToBackend = useDebounceFn(async (prefs: UIPreferences) => {
  try {
    await api.post('/psychologists/settings', { ui: prefs })
    console.log('[useUIPreferences] Synced to backend')
  } catch (error) {
    console.error('[useUIPreferences] Failed to sync to backend:', error)
  }
}, 2000)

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

  return {
    preferences: state,
    setOrbStyle,
    setOrbPosition,
    setDensity,
    fetchPreferences
  }
}
