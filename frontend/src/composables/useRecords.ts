import { ref } from 'vue'
import { api } from '@/services/api'

export interface SearchResult {
  id: string
  patient_id: string
  patient_name?: string
  body: Record<string, any>
  type: string
  similarity?: number
  created_at: string
}

export function useRecords() {
  const searchQuery = ref('')
  const results = ref<SearchResult[]>([])
  const isLoading = ref(false)
  const error = ref<string | null>(null)
  const isSearching = ref(false)
  let debounceTimer: ReturnType<typeof setTimeout> | null = null

  const fetchAllNotes = async () => {
    isLoading.value = true
    error.value = null
    try {
      const data = await api.get('/patients/evolution-notes/all')
      results.value = (data || []).map((note: any) => ({
        id: note.id,
        patient_id: note.patient_id,
        patient_name: note.patient_name,
        body: note.body || {},
        type: note.type || 'evolution',
        created_at: note.created_at,
      }))
    } catch (e: any) {
      error.value = e.message || 'Falha ao carregar notas clínicas.'
      results.value = []
    } finally {
      isLoading.value = false
    }
  }

  const performSearch = async (term: string) => {
    if (!term || !term.trim()) {
      await fetchAllNotes()
      return
    }

    isSearching.value = true
    error.value = null
    try {
      const data = await api.get(`/patients/evolution-notes/search?q=${encodeURIComponent(term.trim())}`)
      results.value = (data || []).map((note: any) => ({
        id: note.id,
        patient_id: note.patient_id,
        patient_name: note.patient_name,
        body: note.body || {},
        type: note.type || 'evolution',
        similarity: note.similarity,
        created_at: note.created_at,
      }))
    } catch (e: any) {
      error.value = e.message || 'Falha ao buscar notas clínicas.'
      results.value = []
    } finally {
      isSearching.value = false
    }
  }

  const debouncedSearch = (term: string) => {
    searchQuery.value = term
    if (debounceTimer) {
      clearTimeout(debounceTimer)
    }
    debounceTimer = setTimeout(() => {
      performSearch(term)
    }, 300)
  }

  const clearSearch = () => {
    searchQuery.value = ''
    if (debounceTimer) {
      clearTimeout(debounceTimer)
      debounceTimer = null
    }
    fetchAllNotes()
  }

  const formatDate = (dateStr: string) => {
    if (!dateStr) return ''
    return new Date(dateStr).toLocaleDateString('pt-BR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
    })
  }

  const getBodyContent = (body: Record<string, any>): string => {
    if (!body) return ''
    if (typeof body === 'string') return body
    if (body.content) return body.content
    if (body.text) return body.text
    if (body.observations) return body.observations
    return Object.values(body).filter(v => typeof v === 'string').join(' ') || ''
  }

  const formatTypeLabel = (type: string): string => {
    const labels: Record<string, string> = {
      evolution: 'Evolucao',
      anamnese: 'Anamnese',
      supervision: 'Supervisao',
      evaluation: 'Avaliacao',
    }
    return labels[type] || type
  }

  return {
    searchQuery,
    results,
    isLoading,
    error,
    isSearching,
    fetchAllNotes,
    debouncedSearch,
    clearSearch,
    formatDate,
    getBodyContent,
    formatTypeLabel,
  }
}
