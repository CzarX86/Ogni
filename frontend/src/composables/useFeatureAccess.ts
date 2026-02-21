import { ref } from 'vue'
import { api } from '@/services/api'

export interface FeatureAccessResult {
  allowed: boolean
  limit_value?: number | null
  source?: string
  feature_code?: string
  as_of?: string
}

export function useFeatureAccess() {
  const loading = ref(false)
  const lastResult = ref<FeatureAccessResult | null>(null)
  const error = ref<string | null>(null)

  const resolveAccess = async (featureCode: string) => {
    if (!featureCode) {
      lastResult.value = { allowed: false, feature_code: featureCode }
      return lastResult.value
    }
    try {
      loading.value = true
      error.value = null
      const res = await api.get('/finance/feature-access/resolve', { params: { feature_code: featureCode } })
      lastResult.value = res as FeatureAccessResult
      return lastResult.value
    } catch (err: any) {
      error.value = err?.message || 'Falha ao resolver acesso de feature.'
      lastResult.value = { allowed: false, feature_code: featureCode, source: 'error' }
      return lastResult.value
    } finally {
      loading.value = false
    }
  }

  return {
    loading,
    lastResult,
    error,
    resolveAccess,
  }
}
