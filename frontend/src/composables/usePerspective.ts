import { ref, computed, watch, onMounted } from 'vue'
import { useAuth } from './useAuth'
import { useUIPreferences } from './useUIPreferences'
import { api } from '../services/api'

export type Perspective = 'owner' | 'psychologist' | 'patient'

const currentPerspective = ref<Perspective>('psychologist')
const verifiedIsOwner = ref(false)

export function usePerspective() {
  const { user } = useAuth()
  const { preferences } = useUIPreferences()
  
  // Initialize perspective from preferences if available, otherwise from localStorage/default
  onMounted(() => {
    if (preferences.value.preferredPerspective) {
      currentPerspective.value = preferences.value.preferredPerspective as Perspective
    } else {
      const stored = localStorage.getItem('user_perspective')
      if (stored) currentPerspective.value = stored as Perspective
    }
  })

  // Watch for preference changes (e.g. after fetchPreferences)
  watch(() => preferences.value.preferredPerspective, (newP) => {
    if (newP && newP !== currentPerspective.value) {
      currentPerspective.value = newP as Perspective
    }
  })

  // Sync with backend on mount or auth change
  watch(user, async (currentUser) => {
    if (currentUser) {
      try {
        const perms = await api.get('/psychologists/permissions')
        verifiedIsOwner.value = perms.is_owner
        
        if (perms.is_owner) {
          console.log('[God Mode] Access Granted for:', currentUser.email)
        } else {
          console.log('[God Mode] Access Denied for:', currentUser.email)
          // Reset if they were owner but lost permissions
          if (currentPerspective.value === 'owner') {
            currentPerspective.value = 'psychologist'
          }
        }
      } catch (e) {
        console.error('Failed to verify owner status:', e)
        verifiedIsOwner.value = false
      }
    } else {
      verifiedIsOwner.value = false
    }
  }, { immediate: true })

  const perspective = computed({
    get: () => currentPerspective.value,
    set: (val: Perspective) => {
      // Security: Do not allow switching to owner perspective if not verified
      if (val === 'owner' && !verifiedIsOwner.value) return
      
      currentPerspective.value = val
      localStorage.setItem('user_perspective', val)
      
      // Persist to backend via UIPreferences
      if (preferences.value.preferredPerspective !== val) {
        preferences.value.preferredPerspective = val
      }
    }
  })

  // Helper to determine if we should show owner-only features
  const isActualOwner = computed(() => verifiedIsOwner.value)
  const showOwnerFeatures = computed(() => verifiedIsOwner.value && perspective.value === 'owner')
  const showPsychologistView = computed(() => perspective.value === 'psychologist' || perspective.value === 'owner')
  const showPatientView = computed(() => perspective.value === 'patient')

  return {
    perspective,
    isActualOwner,
    showOwnerFeatures,
    showPsychologistView,
    showPatientView
  }
}
