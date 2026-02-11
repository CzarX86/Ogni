import { ref, onMounted } from 'vue'
import { auth } from '../services/firebase'
import { onAuthStateChanged } from 'firebase/auth'
import type { User } from 'firebase/auth'
import {
  APP_STORAGE_KEYS,
  clearClientPersistence,
  getSessionValue,
  migrateLocalToSession,
  setSessionValue,
} from '@/services/clientStorage'

export const user = ref<User | null>(null)
export const isAuthLoading = ref(true)

// Check for persisted dev user immediately
const storedDevUser =
  typeof window !== 'undefined'
    ? (getSessionValue(APP_STORAGE_KEYS.devUser) || migrateLocalToSession(APP_STORAGE_KEYS.devUser))
    : null
if (storedDevUser) {
  try {
    user.value = JSON.parse(storedDevUser)
    isAuthLoading.value = false
  } catch {
    // Ignore invalid legacy payloads.
  }
}

export function useAuth() {
  onMounted(() => {
    onAuthStateChanged(auth, (u) => {
      // Prevent Firebase from confirming "null" if we are in dev mode
      if ((user.value as any)?.isDev && !u) return
      
      user.value = u
      isAuthLoading.value = false
    })
  })

  const getToken = async () => {
    if (!user.value) return null
    // Dev bypass override
    if ((user.value as any).isDev) return 'local-dev-token'
    return await user.value.getIdToken()
  }

  const devLogin = () => {
    const devUser = {
      uid: 'local-dev-user',
      email: 'julio.cezar777@gmail.com',
      displayName: 'Dev Owner',
      emailVerified: true,
      isAnonymous: false,
      metadata: {},
      providerData: [],
      refreshToken: '',
      tenantId: null,
      delete: async () => {},
      getIdToken: async () => 'local-dev-token',
      getIdTokenResult: async () => ({} as any),
      reload: async () => {},
      toJSON: () => ({}),
      phoneNumber: null,
      photoURL: null,
      isDev: true // Marker for dev user
    } as any
    user.value = devUser
    setSessionValue(APP_STORAGE_KEYS.devUser, JSON.stringify(devUser))
    isAuthLoading.value = false
  }

  const logout = async () => {
    try {
      await auth.signOut()
    } finally {
      await clearClientPersistence()
      user.value = null
    }
  }

  return {
    user,
    isAuthLoading,
    isAuthenticated: !!user.value,
    getToken,
    devLogin,
    logout
  }
}
