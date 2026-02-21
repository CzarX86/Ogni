import { ref, computed, watch, effectScope, type Ref } from 'vue'
import { useAuth } from './useAuth'
import { useUIPreferences } from './useUIPreferences'
import { api } from '../services/api'
import { APP_STORAGE_KEYS, getSessionValue, migrateLocalToSession, setSessionValue } from '@/services/clientStorage'

export type Perspective = 'owner' | 'psychologist' | 'patient' | 'accountant'

type PerspectiveDeps = {
  user: Ref<any>
  preferredPerspective: Ref<any>
  fetchPreferences: (perspective?: Perspective) => Promise<void>
  setPerspectiveBucket: (perspective: Perspective) => void
}

const isPerspective = (value: unknown): value is Perspective => {
  return value === 'owner' || value === 'psychologist' || value === 'patient' || value === 'accountant'
}

const readSessionPerspective = (): Perspective | null => {
  const raw = getSessionValue(APP_STORAGE_KEYS.userPerspective) || migrateLocalToSession(APP_STORAGE_KEYS.userPerspective)
  return isPerspective(raw) ? raw : null
}

const writeSessionPerspective = (perspective: Perspective) => {
  setSessionValue(APP_STORAGE_KEYS.userPerspective, perspective)
  if (typeof window !== 'undefined') {
    // Backup copy to survive rare browser/sessionStorage resets on refresh.
    window.localStorage.setItem(APP_STORAGE_KEYS.userPerspective, perspective)
  }
}

const bootSessionPerspective = readSessionPerspective()
const currentPerspective = ref<Perspective>(bootSessionPerspective || 'psychologist')
const verifiedIsOwner = ref(bootSessionPerspective === 'owner' || bootSessionPerspective === 'patient')
const verifiedIsAccountant = ref(bootSessionPerspective === 'accountant')
const permissionsReady = ref(false)
const hasManualPerspectiveSelection = ref(false)

let perspectiveRuntimeInitialized = false
let permissionsRequestSeq = 0
const runtimeScope = effectScope(true)

const getErrorStatusCode = (error: unknown): number | null => {
  const status = Number((error as any)?.response?.status)
  return Number.isFinite(status) ? status : null
}

const normalizePerspectiveForUser = (candidate: Perspective): Perspective => {
  if (verifiedIsOwner.value) return candidate
  if (verifiedIsAccountant.value) return candidate === 'accountant' ? 'accountant' : 'psychologist'
  return 'psychologist'
}

const syncPerspectiveFromPreference = (candidateRaw: unknown) => {
  if (hasManualPerspectiveSelection.value) return
  if (!isPerspective(candidateRaw)) return
  const next = permissionsReady.value ? normalizePerspectiveForUser(candidateRaw) : candidateRaw
  if (next !== currentPerspective.value) {
    currentPerspective.value = next
  }
  writeSessionPerspective(next)
}

const initPerspectiveRuntime = ({
  user,
  preferredPerspective,
  fetchPreferences,
  setPerspectiveBucket,
}: PerspectiveDeps) => {
  if (perspectiveRuntimeInitialized) return
  perspectiveRuntimeInitialized = true

  runtimeScope.run(() => {
    watch(
      () => preferredPerspective.value,
      (nextPreference) => {
        const storedPerspective = readSessionPerspective()
        // Session perspective is the active view for the current tab and should
        // not be overridden by backend/default preferences during bootstrap.
        if (
          storedPerspective &&
          !hasManualPerspectiveSelection.value &&
          storedPerspective !== nextPreference
        ) {
          return
        }
        syncPerspectiveFromPreference(nextPreference)
      },
      { immediate: true },
    )

    watch(
      currentPerspective,
      (nextPerspective) => {
        setPerspectiveBucket(nextPerspective)
        writeSessionPerspective(nextPerspective)
        void fetchPreferences(nextPerspective)
      },
      { immediate: true },
    )

    watch(
      user,
      async (currentUser) => {
        if (currentUser) {
          const requestId = ++permissionsRequestSeq
          try {
            const perms = await api.get('/psychologists/permissions')
            if (requestId !== permissionsRequestSeq) return

            permissionsReady.value = true
            verifiedIsOwner.value = !!perms?.is_owner
            verifiedIsAccountant.value = Array.isArray(perms?.roles) ? perms.roles.includes('accountant') : false

            const storedPerspective = readSessionPerspective()
            if (storedPerspective) {
              syncPerspectiveFromPreference(storedPerspective)
            }

            const preferred = isPerspective(preferredPerspective.value) ? preferredPerspective.value : null
            if (!storedPerspective && preferred) {
              syncPerspectiveFromPreference(preferred)
            }

            if (verifiedIsOwner.value) {
              if (!storedPerspective && !preferred) {
                currentPerspective.value = 'owner'
              }
            } else {
              if (verifiedIsAccountant.value) {
                currentPerspective.value = 'accountant'
              } else if (currentPerspective.value === 'owner' || currentPerspective.value === 'accountant') {
                currentPerspective.value = 'psychologist'
              }
            }

            const normalizedCurrent = normalizePerspectiveForUser(currentPerspective.value)
            if (normalizedCurrent !== currentPerspective.value) {
              currentPerspective.value = normalizedCurrent
            }

            writeSessionPerspective(currentPerspective.value)
            if (preferredPerspective.value !== currentPerspective.value) {
              preferredPerspective.value = currentPerspective.value
            }
          } catch (error) {
            if (requestId !== permissionsRequestSeq) return
            console.error('Failed to verify owner status:', error)
            const statusCode = getErrorStatusCode(error)
            const isAuthDenied = statusCode === 401 || statusCode === 403
            if (isAuthDenied) {
              verifiedIsOwner.value = false
              verifiedIsAccountant.value = false
              permissionsReady.value = true
              currentPerspective.value = 'psychologist'
              writeSessionPerspective('psychologist')
              if (preferredPerspective.value !== 'psychologist') {
                preferredPerspective.value = 'psychologist'
              }
            } else {
              // Preserve current perspective on transient failures (network, timeout, etc).
              permissionsReady.value = false
              verifiedIsOwner.value = currentPerspective.value === 'owner' || currentPerspective.value === 'patient'
              verifiedIsAccountant.value = currentPerspective.value === 'accountant'
            }
          }
          return
        }

        permissionsRequestSeq += 1
        verifiedIsOwner.value = false
        verifiedIsAccountant.value = false
        permissionsReady.value = false
        hasManualPerspectiveSelection.value = false
        currentPerspective.value = 'psychologist'
      },
      { immediate: true },
    )
  })
}

export function usePerspective() {
  const { user } = useAuth()
  const { preferences, fetchPreferences, setPerspectiveBucket } = useUIPreferences()

  initPerspectiveRuntime({
    user: user as Ref<any>,
    preferredPerspective: computed({
      get: () => preferences.value.preferredPerspective as Perspective | undefined,
      set: (value) => {
        preferences.value.preferredPerspective = value
      },
    }) as Ref<Perspective | undefined>,
    fetchPreferences: fetchPreferences as (perspective?: Perspective) => Promise<void>,
    setPerspectiveBucket: setPerspectiveBucket as (perspective: Perspective) => void,
  })

  const perspective = computed({
    get: () => currentPerspective.value,
    set: (val: Perspective) => {
      if (val === 'owner' && !verifiedIsOwner.value) return
      if (val === 'accountant' && !verifiedIsOwner.value && !verifiedIsAccountant.value) return
      if (val === 'patient' && !verifiedIsOwner.value) return

      hasManualPerspectiveSelection.value = true
      currentPerspective.value = val
      setPerspectiveBucket(val)
      writeSessionPerspective(val)

      if (preferences.value.preferredPerspective !== val) {
        preferences.value.preferredPerspective = val
      }
    },
  })

  const isActualOwner = computed(() => verifiedIsOwner.value)
  const showOwnerFeatures = computed(() => verifiedIsOwner.value && perspective.value === 'owner')
  const showPsychologistView = computed(() => perspective.value === 'psychologist')
  const showPatientView = computed(() => perspective.value === 'patient')
  const showAccountantView = computed(() => perspective.value === 'accountant')

  return {
    perspective,
    isActualOwner,
    isActualAccountant: computed(() => verifiedIsAccountant.value),
    showOwnerFeatures,
    showPsychologistView,
    showPatientView,
    showAccountantView,
  }
}
