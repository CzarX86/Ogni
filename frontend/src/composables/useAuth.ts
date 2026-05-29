import { ref, computed } from 'vue'
import { supabase } from '@/services/supabase'
import type { User } from '@supabase/supabase-js'
import { clearClientPersistence } from '@/services/clientStorage'

export const user = ref<User | null>(null)
export const isAuthLoading = ref(true)

supabase.auth.onAuthStateChange((_event, session) => {
  user.value = session?.user ?? null
  isAuthLoading.value = false
})

export function useAuth() {
  const isAuthenticated = computed(() => !!user.value)

  const signUp = async (email: string, password: string) => {
    const { data, error } = await supabase.auth.signUp({ email, password })
    return { data, error }
  }

  const signIn = async (email: string, password: string) => {
    const { data, error } = await supabase.auth.signInWithPassword({ email, password })
    return { data, error }
  }

  const resetPassword = async (email: string) => {
    const { data, error } = await supabase.auth.resetPasswordForEmail(email)
    return { data, error }
  }

  const getToken = async (): Promise<string | null> => {
    const { data: { session } } = await supabase.auth.getSession()
    return session?.access_token ?? null
  }

  const logout = async () => {
    await supabase.auth.signOut()
    await clearClientPersistence()
    user.value = null
  }

  return {
    user,
    isAuthLoading,
    isAuthenticated,
    signUp,
    signIn,
    resetPassword,
    getToken,
    logout,
  }
}
