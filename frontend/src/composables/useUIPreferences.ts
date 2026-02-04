import { ref, watch } from 'vue'

interface UIPreferences {
  enableParticles: boolean
  enableDepthEffect: boolean
  themeMode: string
  orbStyle: 'liquid' | 'rorschach' | 'ferrofluid'
  orbPosition: 'navbar' | 'bottom-right'
  sidebarCollapsed: boolean
  enableScreensaver: boolean
  screensaverTimeout: number
}

const STORAGE_KEY = 'psicosecretary-settings-v5'

const getDefaults = (): UIPreferences => ({
  enableParticles: true,
  enableDepthEffect: true,
  themeMode: 'soft-modern',
  orbStyle: 'liquid',
  orbPosition: 'navbar',
  sidebarCollapsed: false,
  enableScreensaver: true,
  screensaverTimeout: 60 // seconds
})

const loadFromStorage = (): UIPreferences => {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (stored) {
      return { ...getDefaults(), ...JSON.parse(stored) }
    }
  } catch (e) {
    console.error('Failed to load preferences:', e)
  }
  return getDefaults()
}

const saveToStorage = (prefs: UIPreferences) => {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs))
    console.log('[useUIPreferences] Saved to storage:', prefs)
  } catch (e) {
    console.error('Failed to save preferences:', e)
  }
}

// Singleton reactive state - initialized once
const state = ref<UIPreferences>(loadFromStorage())

// Auto-save on any change
watch(state, (newVal) => {
  saveToStorage(newVal)
}, { deep: true })

export const useUIPreferences = () => {
  // Toggle functions for explicit control
  const toggleParticles = () => {
    state.value.enableParticles = !state.value.enableParticles
    console.log('[useUIPreferences] Particles toggled to:', state.value.enableParticles)
  }

  const toggleDepthEffect = () => {
    state.value.enableDepthEffect = !state.value.enableDepthEffect
    console.log('[useUIPreferences] Depth toggled to:', state.value.enableDepthEffect)
  }


  const setParticles = (val: boolean) => {
    state.value.enableParticles = val
    console.log('[useUIPreferences] Particles set to:', val)
  }

  const setDepthEffect = (val: boolean) => {
    state.value.enableDepthEffect = val
    console.log('[useUIPreferences] Depth set to:', val)
  }


  const setOrbStyle = (val: 'liquid' | 'rorschach' | 'ferrofluid') => {
    state.value.orbStyle = val
    console.log('[useUIPreferences] Orb style set to:', val)
  }

  const setOrbPosition = (val: 'navbar' | 'bottom-right') => {
    state.value.orbPosition = val
    console.log('[useUIPreferences] Orb position set to:', val)
  }

  const setScreensaverEnabled = (val: boolean) => {
    state.value.enableScreensaver = val
  }

  const setScreensaverTimeout = (val: number) => {
    state.value.screensaverTimeout = val
  }

  return {
    preferences: state,
    toggleParticles,
    toggleDepthEffect,
    setParticles,
    setDepthEffect,
    setOrbStyle,
    setOrbPosition,
    setScreensaverEnabled,
    setScreensaverTimeout
  }
}
