import { ref, onMounted } from 'vue'
import { auth } from '../services/firebase'
import { onAuthStateChanged } from 'firebase/auth'
import type { User } from 'firebase/auth'

const user = ref<User | null>(null)
const isAuthLoading = ref(true)

export function useAuth() {
  onMounted(() => {
    onAuthStateChanged(auth, (u) => {
      user.value = u
      isAuthLoading.value = false
    })
  })

  const getToken = async () => {
    if (!user.value) return null
    return await user.value.getIdToken()
  }

  return {
    user,
    isAuthLoading,
    isAuthenticated: !!user.value,
    getToken
  }
}
