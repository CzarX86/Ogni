<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import Badge from '@/components/ui/badge'
import { Spinner } from '@/components/ui/spinner'
import {
  Brain,
  CheckCircle2,
  Clock3,
  Eye,
  FileText,
  RefreshCcw,
  RotateCcw,
  Save,
  ShieldX,
  SlidersHorizontal,
  ThumbsUp,
} from 'lucide-vue-next'

interface FeedbackItem {
  id: string
  rating: 'like' | 'dislike' | string
  content: string
  path?: string
  status?: 'pending_curation' | 'curated' | 'discarded' | string
  tenant_id?: string
  user_comment?: string
  timestamp?: string
  curated_at?: string
  curated_by?: string
}

type CuratorFilter = 'all' | 'pending_curation' | 'curated' | 'discarded'
type CuratorTab = 'feedback' | 'prompts'

interface PromptBundle {
  id: string
  name: string
  group: string
  kind: string
  description?: string
  placeholders?: string[]
  sample_context?: Record<string, any>
  usage_map?: PromptUsageEntry[]
  source?: string
  is_custom?: boolean
  auto_registered?: boolean
  curation_status?: 'ready' | 'needs_curation' | string
  sort_order?: number
  current_template: string
  default_template: string
  is_overridden: boolean
  version: number
  notes?: string | null
  updated_by?: string | null
  updated_at?: string | null
  model_override?: string | null
  playground_default_input?: string
}

interface PromptUsageEntry {
  surface?: string
  screen?: string
  route?: string
  function?: string
  endpoint?: string
  file?: string
  notes?: string
}

interface PromptModelOption {
  id: string
  label: string
  provider: string
  available: boolean
  availability_reason?: string | null
}

interface PromptCompareResult {
  model_id: string
  provider: string
  ok: boolean
  output: string
  error?: string | null
  input_tokens?: number
  output_tokens?: number
  total_tokens?: number
  latency_ms?: number
}

const route = useRoute()
const router = useRouter()
const activeTab = ref<CuratorTab>('feedback')
const feedbackLogs = ref<FeedbackItem[]>([])
const isLoading = ref(true)
const isRefreshing = ref(false)
const filter = ref<CuratorFilter>('pending_curation')
const updating = ref<Record<string, boolean>>({})
const promptItems = ref<PromptBundle[]>([])
const promptGroups = ref<string[]>([])
const selectedPromptId = ref('')
const selectedPrompt = ref<PromptBundle | null>(null)
const promptEditor = ref('')
const promptNameDraft = ref('')
const promptGroupDraft = ref('')
const promptKindDraft = ref('template')
const promptDescriptionDraft = ref('')
const promptPlaceholdersDraft = ref('')
const promptUsageDraft = ref('[]')
const promptSortOrderDraft = ref('9999')
const promptDefaultInputDraft = ref('')
const promptNotesDraft = ref('')
const promptPreview = ref('')
const promptInputText = ref('')
const promptSearch = ref('')
const promptGroup = ref('all')
const promptModelOptions = ref<PromptModelOption[]>([])
const selectedPromptModelOverride = ref('__none__')
const promptCompareResults = ref<PromptCompareResult[]>([])
const isPromptLoading = ref(false)
const isPromptRefreshing = ref(false)
const isPromptSaving = ref(false)
const isPromptComparing = ref(false)
const isPromptModelSaving = ref(false)
const isPromptResetting = ref(false)
const isPromptPreviewLoading = ref(false)
const isPromptDefinitionSaving = ref(false)
const isPromptCreating = ref(false)
const showCreatePromptForm = ref(false)
const createPromptId = ref('')
const createPromptName = ref('')
const createPromptGroup = ref('Prompts Customizados')
const createPromptKind = ref('template')
const createPromptDescription = ref('')
const createPromptTemplate = ref('')
const createPromptPlaceholders = ref('')
const createPromptDefaultInput = ref('')
const createPromptUsageDraft = ref('[]')

const stats = computed(() => {
  const total = feedbackLogs.value.length
  const pending = feedbackLogs.value.filter((item) => (item.status || 'pending_curation') === 'pending_curation').length
  const curated = feedbackLogs.value.filter((item) => item.status === 'curated').length
  const discarded = feedbackLogs.value.filter((item) => item.status === 'discarded').length
  const positive = feedbackLogs.value.filter((item) => item.rating === 'like').length
  const critical = feedbackLogs.value.filter((item) => item.rating === 'dislike').length

  return { total, pending, curated, discarded, positive, critical }
})

const filteredFeedbacks = computed(() => {
  if (filter.value === 'all') return feedbackLogs.value
  return feedbackLogs.value.filter((item) => (item.status || 'pending_curation') === filter.value)
})
const isCurrentTabLoading = computed(() => {
  return activeTab.value === 'prompts' ? isPromptLoading.value : isLoading.value
})
const refreshBusy = computed(() => {
  return activeTab.value === 'prompts' ? isPromptRefreshing.value : isRefreshing.value
})
const promptGroupOptions = computed(() => ['all', ...promptGroups.value])
const selectedPromptTitle = computed(() => selectedPrompt.value?.name || selectedPromptId.value || 'Prompt')
const availableComparisonModelIds = computed(() => {
  return promptModelOptions.value.map((item) => item.id)
})
const usageCountLabel = (bundle: PromptBundle) => {
  const count = Array.isArray(bundle.usage_map) ? bundle.usage_map.length : 0
  return `${count} uso${count === 1 ? '' : 's'}`
}

const parsePlaceholdersDraft = (raw: string) => {
  return (raw || '')
    .split(',')
    .map((item) => item.trim())
    .filter((item, idx, arr) => item.length > 0 && arr.indexOf(item) === idx)
}

const parseUsageDraft = (raw: string): PromptUsageEntry[] => {
  const text = (raw || '').trim()
  if (!text) return []
  try {
    const parsed = JSON.parse(text)
    if (!Array.isArray(parsed)) {
      throw new Error('Formato inválido: use um array JSON.')
    }
    return parsed
      .filter((item) => item && typeof item === 'object')
      .map((item: any) => ({
        surface: String(item.surface || '').trim(),
        screen: String(item.screen || '').trim(),
        route: String(item.route || '').trim(),
        function: String(item.function || '').trim(),
        endpoint: String(item.endpoint || '').trim(),
        file: String(item.file || '').trim(),
        notes: String(item.notes || '').trim(),
      }))
      .filter((entry) => entry.screen || entry.function || entry.endpoint || entry.file)
  } catch (error: any) {
    throw new Error(error?.message || 'JSON inválido em mapeamento de uso.')
  }
}

const formatDate = (value?: string) => {
  if (!value) return '-'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '-'
  return date.toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

const statusLabel = (status?: string) => {
  switch (status) {
    case 'curated':
      return 'Curado'
    case 'discarded':
      return 'Descartado'
    default:
      return 'Pendente'
  }
}

const statusVariant = (status?: string) => {
  switch (status) {
    case 'curated':
      return 'default'
    case 'discarded':
      return 'destructive'
    default:
      return 'secondary'
  }
}

const fetchFeedback = async (refresh = false) => {
  try {
    if (refresh) isRefreshing.value = true
    else isLoading.value = true

    feedbackLogs.value = await api.get('/feedback/all', { params: { limit: 200 } })
  } catch (e: any) {
    console.error('Failed to fetch curator data:', e)
    toast.error(e?.message || 'Erro ao carregar dados de curadoria.')
  } finally {
    isLoading.value = false
    isRefreshing.value = false
  }
}

const syncPromptQuery = async (promptId: string) => {
  const currentTab = String(route.query.tab || '')
  const currentPromptId = String(route.query.prompt_id || '')
  if (currentTab === 'prompts' && currentPromptId === promptId) return
  await router.replace({
    query: {
      ...route.query,
      tab: 'prompts',
      prompt_id: promptId,
    },
  })
}

const openPrompt = async (promptId: string, syncRoute = true) => {
  if (!promptId) return
  try {
    const bundle: any = await api.get(`/admin/ai-prompts/${promptId}`)
    selectedPromptId.value = promptId
    selectedPrompt.value = bundle
    promptNameDraft.value = String(bundle?.name || '')
    promptGroupDraft.value = String(bundle?.group || '')
    promptKindDraft.value = String(bundle?.kind || 'template')
    promptDescriptionDraft.value = String(bundle?.description || '')
    promptPlaceholdersDraft.value = Array.isArray(bundle?.placeholders) ? bundle.placeholders.join(', ') : ''
    promptSortOrderDraft.value = String(bundle?.sort_order ?? 9999)
    promptDefaultInputDraft.value = String(bundle?.playground_default_input || '')
    promptUsageDraft.value = JSON.stringify(bundle?.usage_map || [], null, 2)
    promptEditor.value = String(bundle?.current_template || '')
    promptNotesDraft.value = String(bundle?.notes || '')
    promptInputText.value = String(bundle?.playground_default_input || '')
    selectedPromptModelOverride.value = String(bundle?.model_override || '__none__')
    promptCompareResults.value = []
    promptPreview.value = ''
    if (syncRoute) {
      await syncPromptQuery(promptId)
    }
  } catch (e: any) {
    console.error('Failed to open prompt:', e)
    toast.error(e?.response?.data?.detail || e?.message || 'Falha ao abrir prompt.')
  }
}

const fetchPromptModels = async () => {
  try {
    const payload: any = await api.get('/admin/ai-prompts/models')
    promptModelOptions.value = Array.isArray(payload?.items) ? payload.items : []
  } catch (e: any) {
    console.error('Failed to fetch prompt model options:', e)
    toast.error(e?.response?.data?.detail || e?.message || 'Falha ao carregar modelos para playground.')
  }
}

const fetchPrompts = async (refresh = false) => {
  try {
    if (refresh) isPromptRefreshing.value = true
    else isPromptLoading.value = true

    const params: Record<string, string> = {}
    const group = promptGroup.value.trim()
    const search = promptSearch.value.trim()
    if (group && group !== 'all') params.group = group
    if (search) params.search = search

    const payload: any = await api.get('/admin/ai-prompts', { params })
    promptItems.value = Array.isArray(payload?.items) ? payload.items : []
    promptGroups.value = Array.isArray(payload?.groups) ? payload.groups : []
    if (promptModelOptions.value.length === 0) {
      await fetchPromptModels()
    }

    const promptIdFromRoute = String(route.query.prompt_id || '').trim()
    const availableIds = new Set(promptItems.value.map((item) => item.id))
    const fallbackId = promptItems.value[0]?.id || ''
    const targetId =
      (promptIdFromRoute && availableIds.has(promptIdFromRoute) && promptIdFromRoute)
      || (selectedPromptId.value && availableIds.has(selectedPromptId.value) && selectedPromptId.value)
      || fallbackId

    if (targetId) {
      await openPrompt(targetId, false)
      await syncPromptQuery(targetId)
    } else {
      selectedPromptId.value = ''
      selectedPrompt.value = null
      promptNameDraft.value = ''
      promptGroupDraft.value = ''
      promptKindDraft.value = 'template'
      promptDescriptionDraft.value = ''
      promptPlaceholdersDraft.value = ''
      promptUsageDraft.value = '[]'
      promptSortOrderDraft.value = '9999'
      promptDefaultInputDraft.value = ''
      promptEditor.value = ''
      promptNotesDraft.value = ''
      promptPreview.value = ''
    }
  } catch (e: any) {
    console.error('Failed to fetch prompt bundles:', e)
    toast.error(e?.response?.data?.detail || e?.message || 'Erro ao carregar prompts.')
  } finally {
    isPromptLoading.value = false
    isPromptRefreshing.value = false
  }
}

const loadPromptPreview = async () => {
  if (!selectedPromptId.value) return
  try {
    isPromptPreviewLoading.value = true
    const payload: any = await api.get(`/admin/ai-prompts/${selectedPromptId.value}/preview`)
    promptPreview.value = String(payload?.preview || '')
  } catch (e: any) {
    console.error('Failed to preview prompt:', e)
    toast.error(e?.response?.data?.detail || e?.message || 'Falha ao gerar preview do prompt.')
  } finally {
    isPromptPreviewLoading.value = false
  }
}

const savePromptDefinitionMetadata = async () => {
  if (!selectedPromptId.value) return
  try {
    isPromptDefinitionSaving.value = true
    const usageMap = parseUsageDraft(promptUsageDraft.value)
    const payload = {
      name: promptNameDraft.value.trim(),
      group: promptGroupDraft.value.trim(),
      kind: promptKindDraft.value.trim(),
      description: promptDescriptionDraft.value.trim(),
      sort_order: Number(promptSortOrderDraft.value || 9999),
      placeholders: parsePlaceholdersDraft(promptPlaceholdersDraft.value),
      playground_default_input: promptDefaultInputDraft.value.trim() || null,
      usage_map: usageMap,
      auto_registered: false,
    }
    const response: any = await api.put(`/admin/ai-prompts/${selectedPromptId.value}/definition`, payload)
    selectedPrompt.value = response?.item || selectedPrompt.value
    toast.success('Mapeamento e metadados salvos com sucesso.')
    await fetchPrompts(true)
  } catch (e: any) {
    console.error('Failed to save prompt definition metadata:', e)
    toast.error(e?.response?.data?.detail || e?.message || 'Falha ao salvar metadados do prompt.')
  } finally {
    isPromptDefinitionSaving.value = false
  }
}

const createPromptFromCurator = async () => {
  try {
    if (!createPromptId.value.trim()) {
      toast.error('Informe um ID para o novo prompt.')
      return
    }
    if (!createPromptName.value.trim()) {
      toast.error('Informe o nome do novo prompt.')
      return
    }
    if (!createPromptTemplate.value.trim()) {
      toast.error('Informe o template padrão do novo prompt.')
      return
    }
    isPromptCreating.value = true
    const usageMap = parseUsageDraft(createPromptUsageDraft.value)
    const payload = {
      id: createPromptId.value.trim(),
      name: createPromptName.value.trim(),
      group: createPromptGroup.value.trim() || 'Prompts Customizados',
      kind: createPromptKind.value.trim() || 'template',
      description: createPromptDescription.value.trim() || null,
      default_template: createPromptTemplate.value,
      placeholders: parsePlaceholdersDraft(createPromptPlaceholders.value),
      playground_default_input: createPromptDefaultInput.value.trim() || null,
      usage_map: usageMap,
    }
    await api.post('/admin/ai-prompts', payload)
    toast.success('Novo prompt cadastrado.')

    const createdId = payload.id
    createPromptId.value = ''
    createPromptName.value = ''
    createPromptGroup.value = 'Prompts Customizados'
    createPromptKind.value = 'template'
    createPromptDescription.value = ''
    createPromptTemplate.value = ''
    createPromptPlaceholders.value = ''
    createPromptDefaultInput.value = ''
    createPromptUsageDraft.value = '[]'
    showCreatePromptForm.value = false

    await fetchPrompts(true)
    await openPrompt(createdId)
  } catch (e: any) {
    console.error('Failed to create prompt definition:', e)
    toast.error(e?.response?.data?.detail || e?.message || 'Falha ao cadastrar novo prompt.')
  } finally {
    isPromptCreating.value = false
  }
}

const savePromptOverride = async () => {
  if (!selectedPromptId.value) return
  if (!promptEditor.value.trim()) {
    toast.error('O template do prompt não pode ficar vazio.')
    return
  }
  try {
    isPromptSaving.value = true
    const response: any = await api.put(`/admin/ai-prompts/${selectedPromptId.value}`, {
      template: promptEditor.value,
      notes: promptNotesDraft.value.trim() || null,
    })
    selectedPrompt.value = response?.item || selectedPrompt.value
    toast.success('Prompt atualizado com sucesso.')
    await fetchPrompts(true)
  } catch (e: any) {
    console.error('Failed to save prompt override:', e)
    toast.error(e?.response?.data?.detail || e?.message || 'Falha ao salvar override do prompt.')
  } finally {
    isPromptSaving.value = false
  }
}

const resetPromptOverride = async () => {
  if (!selectedPromptId.value) return
  try {
    isPromptResetting.value = true
    await api.delete(`/admin/ai-prompts/${selectedPromptId.value}/override`)
    toast.success('Override removido. Prompt voltou ao padrão.')
    await fetchPrompts(true)
  } catch (e: any) {
    console.error('Failed to reset prompt override:', e)
    toast.error(e?.response?.data?.detail || e?.message || 'Falha ao remover override.')
  } finally {
    isPromptResetting.value = false
  }
}

const savePromptModelOverride = async () => {
  if (!selectedPromptId.value) return
  try {
    isPromptModelSaving.value = true
    const modelId = selectedPromptModelOverride.value === '__none__' ? null : selectedPromptModelOverride.value
    const response: any = await api.put(`/admin/ai-prompts/${selectedPromptId.value}/model-override`, {
      model_id: modelId,
    })
    selectedPrompt.value = response?.item || selectedPrompt.value
    toast.success(response?.message || 'Override de modelo atualizado.')
    await fetchPrompts(true)
  } catch (e: any) {
    console.error('Failed to save prompt model override:', e)
    toast.error(e?.response?.data?.detail || e?.message || 'Falha ao salvar override de modelo.')
  } finally {
    isPromptModelSaving.value = false
  }
}

const comparePromptAcrossModels = async () => {
  if (!selectedPromptId.value) return
  if (!promptInputText.value.trim()) {
    toast.error('Informe uma chamada de teste para comparar os modelos.')
    return
  }
  try {
    isPromptComparing.value = true
    promptCompareResults.value = []
    const payload: any = await api.post(`/admin/ai-prompts/${selectedPromptId.value}/compare`, {
      template: promptEditor.value,
      input_text: promptInputText.value,
      model_ids: availableComparisonModelIds.value,
    })
    promptCompareResults.value = Array.isArray(payload?.results) ? payload.results : []
  } catch (e: any) {
    console.error('Failed to compare prompt outputs:', e)
    toast.error(e?.response?.data?.detail || e?.message || 'Falha ao comparar saída entre modelos.')
  } finally {
    isPromptComparing.value = false
  }
}

const switchTab = async (tab: CuratorTab) => {
  activeTab.value = tab
  if (tab === 'prompts') {
    if (promptItems.value.length === 0) {
      await fetchPrompts()
    }
    await router.replace({
      query: {
        ...route.query,
        tab: 'prompts',
        ...(selectedPromptId.value ? { prompt_id: selectedPromptId.value } : {}),
      },
    })
  } else {
    if (feedbackLogs.value.length === 0) {
      await fetchFeedback()
    }
    const nextQuery: Record<string, any> = { ...route.query }
    delete nextQuery.tab
    delete nextQuery.prompt_id
    await router.replace({ query: nextQuery })
  }
}

const refreshActiveTab = async () => {
  if (activeTab.value === 'prompts') {
    await fetchPrompts(true)
  } else {
    await fetchFeedback(true)
  }
}

const updateFeedbackStatus = async (id: string, status: 'pending_curation' | 'curated' | 'discarded') => {
  try {
    updating.value[id] = true
    await api.patch(`/feedback/${id}/status`, { status })
    toast.success('Status atualizado com sucesso.')
    await fetchFeedback(true)
  } catch (e: any) {
    console.error('Failed to update feedback status:', e)
    toast.error(e?.message || 'Falha ao atualizar status.')
  } finally {
    updating.value[id] = false
  }
}

onMounted(() => {
  fetchPromptModels()
  const tabFromRoute = String(route.query.tab || '').trim().toLowerCase()
  if (tabFromRoute === 'prompts') {
    activeTab.value = 'prompts'
    fetchPrompts()
    return
  }
  activeTab.value = 'feedback'
  fetchFeedback()
})

watch(
  () => [String(route.query.tab || ''), String(route.query.prompt_id || '')],
  async ([tab, promptId]) => {
    const nextTab: CuratorTab = tab === 'prompts' ? 'prompts' : 'feedback'
    if (nextTab !== activeTab.value) {
      activeTab.value = nextTab
      if (nextTab === 'prompts' && promptItems.value.length === 0) {
        await fetchPrompts()
      }
      if (nextTab === 'feedback' && feedbackLogs.value.length === 0) {
        await fetchFeedback()
      }
    }

    if (nextTab === 'prompts' && promptId && promptId !== selectedPromptId.value) {
      await openPrompt(promptId, false)
    }
  },
)
</script>

<template>
  <div class="max-w-7xl mx-auto space-y-6">
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div>
        <div class="flex items-center gap-3 mb-1">
          <div class="w-10 h-10 rounded-2xl bg-emerald-600 flex items-center justify-center text-white shadow-lg shadow-emerald-500/20">
            <Brain class="w-6 h-6" />
          </div>
          <h1 class="text-3xl font-bold text-slate-900 tracking-tight">Curadoria de IA</h1>
        </div>
        <p class="text-slate-500">
          {{ activeTab === 'prompts' ? 'Gerencie prompts e overrides da plataforma.' : 'Monitore feedbacks, aprove respostas úteis e descarte ruído.' }}
        </p>
      </div>

      <Button class="rounded-full bg-slate-800 text-white shadow-md hover:bg-slate-700 hover:shadow-lg hover:-translate-y-px active:scale-95 transition-all duration-300" :disabled="refreshBusy" @click="refreshActiveTab">
        <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': refreshBusy }" />
        {{ activeTab === 'prompts' ? 'Atualizar prompts' : 'Atualizar fila' }}
      </Button>
    </header>

    <div class="flex items-center gap-2">
      <Button variant="ghost" class="rounded-full" :class="{ 'bg-slate-100': activeTab === 'feedback' }" @click="switchTab('feedback')">
        Feedback
      </Button>
      <Button variant="ghost" class="rounded-full" :class="{ 'bg-slate-100': activeTab === 'prompts' }" @click="switchTab('prompts')">
        Prompts
      </Button>
    </div>

    <div v-if="isCurrentTabLoading" class="flex justify-center py-24">
      <Spinner class="w-8 h-8" />
    </div>

    <template v-else>
      <template v-if="activeTab === 'feedback'">
        <section class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <Card class="rounded-3xl border-none shadow-sm">
            <CardContent class="p-6">
              <p class="text-[11px] font-bold uppercase tracking-widest text-slate-500">Pendentes</p>
              <p class="text-3xl font-black text-slate-900 mt-2">{{ stats.pending }}</p>
            </CardContent>
          </Card>

          <Card class="rounded-3xl border-none shadow-sm">
            <CardContent class="p-6">
              <p class="text-[11px] font-bold uppercase tracking-widest text-slate-500">Curados</p>
              <p class="text-3xl font-black text-slate-900 mt-2">{{ stats.curated }}</p>
            </CardContent>
          </Card>

          <Card class="rounded-3xl border-none shadow-sm">
            <CardContent class="p-6">
              <p class="text-[11px] font-bold uppercase tracking-widest text-slate-500">Positivos</p>
              <p class="text-3xl font-black text-slate-900 mt-2">{{ stats.positive }}</p>
            </CardContent>
          </Card>

          <Card class="rounded-3xl border-none shadow-sm">
            <CardContent class="p-6">
              <p class="text-[11px] font-bold uppercase tracking-widest text-slate-500">Críticos</p>
              <p class="text-3xl font-black text-slate-900 mt-2">{{ stats.critical }}</p>
            </CardContent>
          </Card>
        </section>

        <Card class="rounded-3xl border-none shadow-sm overflow-hidden">
          <CardHeader class="border-b border-slate-100">
            <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
              <div>
                <CardTitle class="text-xl">Fila de Feedback</CardTitle>
                <CardDescription>Use os filtros para operar a curadoria por status.</CardDescription>
              </div>
              <div class="flex items-center gap-2">
                <Button variant="ghost" class="rounded-full" :class="{ 'bg-slate-100': filter === 'all' }" @click="filter = 'all'">Todos</Button>
                <Button variant="ghost" class="rounded-full" :class="{ 'bg-amber-100 text-amber-800': filter === 'pending_curation' }" @click="filter = 'pending_curation'">Pendentes</Button>
                <Button variant="ghost" class="rounded-full" :class="{ 'bg-emerald-100 text-emerald-800': filter === 'curated' }" @click="filter = 'curated'">Curados</Button>
                <Button variant="ghost" class="rounded-full" :class="{ 'bg-rose-100 text-rose-800': filter === 'discarded' }" @click="filter = 'discarded'">Descartados</Button>
              </div>
            </div>
          </CardHeader>

          <CardContent class="p-0">
            <div v-if="filteredFeedbacks.length === 0" class="p-12 text-center text-slate-500 text-sm">
              Nenhum feedback para o filtro selecionado.
            </div>

            <div class="divide-y divide-slate-100">
              <div v-for="log in filteredFeedbacks" :key="log.id" class="p-6">
                <div class="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
                  <div class="space-y-3 flex-1">
                    <div class="flex flex-wrap items-center gap-2">
                      <Badge :variant="log.rating === 'like' ? 'default' : 'destructive'">
                        {{ log.rating === 'like' ? 'Positivo' : 'Crítico' }}
                      </Badge>
                      <Badge :variant="statusVariant(log.status)">
                        {{ statusLabel(log.status) }}
                      </Badge>
                      <span class="text-xs text-slate-400">{{ formatDate(log.timestamp) }}</span>
                    </div>

                    <p class="text-sm text-slate-700 leading-relaxed bg-slate-50 border border-slate-100 rounded-2xl p-4">
                      {{ log.content }}
                    </p>

                    <div class="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
                      <span class="inline-flex items-center gap-1">
                        <Clock3 class="w-3.5 h-3.5" />
                        tenant: {{ log.tenant_id || '-' }}
                      </span>
                      <span class="inline-flex items-center gap-1">
                        <ThumbsUp class="w-3.5 h-3.5" />
                        rota: {{ log.path || '-' }}
                      </span>
                      <span v-if="log.curated_by" class="inline-flex items-center gap-1">
                        <CheckCircle2 class="w-3.5 h-3.5" />
                        por: {{ log.curated_by }}
                      </span>
                    </div>
                  </div>

                  <div class="flex items-center gap-2 lg:flex-col lg:items-end">
                    <Button
                      size="sm"
                      class="rounded-full"
                      :disabled="updating[log.id]"
                      @click="updateFeedbackStatus(log.id, 'curated')"
                    >
                      Aprovar
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      class="rounded-full"
                      :disabled="updating[log.id]"
                      @click="updateFeedbackStatus(log.id, 'pending_curation')"
                    >
                      Reabrir
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      class="rounded-full text-red-600 hover:text-red-700"
                      :disabled="updating[log.id]"
                      @click="updateFeedbackStatus(log.id, 'discarded')"
                    >
                      <ShieldX class="w-4 h-4 mr-1" />
                      Descartar
                    </Button>
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </template>

      <section v-else class="grid grid-cols-1 xl:grid-cols-[340px_1fr] gap-6">
        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-xl flex items-center gap-2">
              <SlidersHorizontal class="w-5 h-5" />
              Prompts
            </CardTitle>
            <CardDescription>Mapeie uso por tela/função e mantenha prompts por esta tela.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-4">
            <div class="rounded-2xl border border-slate-200 bg-slate-50 p-3 space-y-3">
              <div class="flex items-center justify-between gap-2">
                <p class="text-xs font-bold uppercase tracking-widest text-slate-500">Cadastro de novo prompt</p>
                <Button variant="outline" size="sm" class="rounded-full h-7 text-[11px]" @click="showCreatePromptForm = !showCreatePromptForm">
                  {{ showCreatePromptForm ? 'Fechar' : 'Novo Prompt' }}
                </Button>
              </div>

              <div v-if="showCreatePromptForm" class="space-y-2.5">
                <Input v-model="createPromptId" class="rounded-xl" placeholder="ID único (ex: reminders.daily_summary)" />
                <Input v-model="createPromptName" class="rounded-xl" placeholder="Nome amigável" />
                <div class="grid grid-cols-[1fr_110px] gap-2">
                  <Input v-model="createPromptGroup" class="rounded-xl" placeholder="Grupo" />
                  <select v-model="createPromptKind" class="h-10 rounded-xl border border-slate-200 bg-white px-3 text-sm text-slate-700">
                    <option value="template">template</option>
                    <option value="lines">lines</option>
                    <option value="text">text</option>
                  </select>
                </div>
                <Input v-model="createPromptDescription" class="rounded-xl" placeholder="Descrição (opcional)" />
                <Input v-model="createPromptPlaceholders" class="rounded-xl" placeholder="Placeholders (csv): patient_name, date" />
                <Input v-model="createPromptDefaultInput" class="rounded-xl" placeholder="Input padrão do playground (opcional)" />
                <Textarea
                  v-model="createPromptTemplate"
                  class="min-h-[110px] rounded-xl border border-slate-200 bg-white text-sm"
                  placeholder="Template padrão do prompt"
                />
                <Textarea
                  v-model="createPromptUsageDraft"
                  class="min-h-[110px] rounded-xl border border-slate-200 bg-white text-xs font-mono"
                  placeholder='JSON array de mapeamento de uso. Ex: [{"screen":"Agenda","function":"POST /chat/","endpoint":"POST /chat/","file":"frontend/src/components/agenda/TimelineWidget.vue"}]'
                />
                <Button class="rounded-full w-full" :disabled="isPromptCreating" @click="createPromptFromCurator">
                  {{ isPromptCreating ? 'Cadastrando...' : 'Cadastrar prompt' }}
                </Button>
              </div>
            </div>

            <div class="space-y-2">
              <Input
                v-model="promptSearch"
                class="rounded-xl"
                placeholder="Buscar por id, nome ou grupo"
                @keyup.enter="fetchPrompts(true)"
              />
              <div class="grid grid-cols-[1fr_auto] gap-2">
                <select
                  v-model="promptGroup"
                  class="h-10 rounded-xl border border-slate-200 bg-white px-3 text-sm text-slate-700"
                >
                  <option v-for="groupName in promptGroupOptions" :key="groupName" :value="groupName">
                    {{ groupName === 'all' ? 'Todos os grupos' : groupName }}
                  </option>
                </select>
                <Button variant="outline" class="rounded-xl" @click="fetchPrompts(true)">
                  Filtrar
                </Button>
              </div>
            </div>

            <div v-if="promptItems.length === 0" class="rounded-2xl border border-slate-100 bg-slate-50 p-4 text-sm text-slate-500">
              Nenhum prompt encontrado com os filtros atuais.
            </div>

            <div v-else class="max-h-[480px] overflow-y-auto space-y-2 pr-1">
              <button
                v-for="item in promptItems"
                :key="item.id"
                type="button"
                class="w-full text-left rounded-2xl border p-3 transition-all"
                :class="selectedPromptId === item.id ? 'border-emerald-200 bg-emerald-50/70' : 'border-slate-100 bg-white hover:bg-slate-50'"
                @click="openPrompt(item.id)"
              >
                <p class="text-sm font-semibold text-slate-800">{{ item.name }}</p>
                <p class="text-xs text-slate-500 mt-1">{{ item.id }}</p>
                <div class="mt-2 flex items-center gap-2">
                  <Badge :variant="item.is_overridden ? 'default' : 'secondary'">
                    {{ item.is_overridden ? `Override v${item.version}` : 'Padrão' }}
                  </Badge>
                  <span class="text-[11px] text-slate-500">{{ item.group }}</span>
                  <Badge v-if="item.curation_status === 'needs_curation'" variant="destructive">Pendente</Badge>
                </div>
                <p class="text-[11px] text-slate-500 mt-1">{{ usageCountLabel(item) }}</p>
              </button>
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader class="border-b border-slate-100">
            <div class="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
              <div>
                <CardTitle class="text-xl flex items-center gap-2">
                  <FileText class="w-5 h-5" />
                  {{ selectedPromptTitle }}
                </CardTitle>
                <CardDescription>
                  {{ selectedPrompt?.id || 'Selecione um prompt para editar.' }}
                </CardDescription>
              </div>
              <div class="flex items-center gap-2">
                <Badge v-if="selectedPrompt" :variant="selectedPrompt.is_overridden ? 'default' : 'secondary'">
                  {{ selectedPrompt.is_overridden ? `Override v${selectedPrompt.version}` : 'Padrão' }}
                </Badge>
                <Badge v-if="selectedPrompt" variant="secondary">{{ selectedPrompt.group }}</Badge>
                <Badge v-if="selectedPrompt?.curation_status === 'needs_curation'" variant="destructive">Pendente de Curadoria</Badge>
              </div>
            </div>
          </CardHeader>

          <CardContent class="space-y-4 pt-6">
            <div v-if="!selectedPrompt" class="rounded-2xl border border-slate-100 bg-slate-50 p-6 text-sm text-slate-500">
              Selecione um prompt para carregar o editor.
            </div>

            <template v-else>
              <div class="rounded-2xl border border-slate-100 bg-slate-50 p-4 space-y-3">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Mapeamento e metadados</p>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
                  <Input v-model="promptNameDraft" class="rounded-xl" placeholder="Nome do prompt" />
                  <Input v-model="promptGroupDraft" class="rounded-xl" placeholder="Grupo" />
                </div>
                <div class="grid grid-cols-1 md:grid-cols-[160px_1fr_120px] gap-3">
                  <select
                    v-model="promptKindDraft"
                    class="h-10 rounded-xl border border-slate-200 bg-white px-3 text-sm text-slate-700"
                  >
                    <option value="template">template</option>
                    <option value="lines">lines</option>
                    <option value="text">text</option>
                  </select>
                  <Input v-model="promptPlaceholdersDraft" class="rounded-xl" placeholder="Placeholders (csv)" />
                  <Input v-model="promptSortOrderDraft" class="rounded-xl" placeholder="sort_order" />
                </div>
                <Input
                  v-model="promptDefaultInputDraft"
                  class="rounded-xl"
                  placeholder="Input padrão do playground"
                />
                <Textarea
                  v-model="promptDescriptionDraft"
                  class="min-h-[70px] rounded-xl border border-slate-200 bg-white text-sm"
                  placeholder="Descrição funcional do prompt"
                />
                <Textarea
                  v-model="promptUsageDraft"
                  class="min-h-[140px] rounded-xl border border-slate-200 bg-white text-xs font-mono"
                  placeholder='JSON array de uso por tela/função. Ex: [{"screen":"Agenda","function":"POST /chat/","endpoint":"POST /chat/","file":"frontend/src/components/agenda/TimelineWidget.vue"}]'
                />
                <div class="flex justify-end">
                  <Button variant="outline" class="rounded-full" :disabled="isPromptDefinitionSaving" @click="savePromptDefinitionMetadata">
                    {{ isPromptDefinitionSaving ? 'Salvando metadados...' : 'Salvar mapeamento e metadados' }}
                  </Button>
                </div>
              </div>

              <div class="rounded-2xl border border-slate-100 bg-white p-4 space-y-2">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Onde este prompt é usado</p>
                <div v-if="!selectedPrompt.usage_map || selectedPrompt.usage_map.length === 0" class="text-xs text-slate-500">
                  Sem mapeamento de uso registrado.
                </div>
                <div v-else class="space-y-2">
                  <div
                    v-for="(usage, index) in selectedPrompt.usage_map"
                    :key="`${selectedPrompt.id}-usage-${index}`"
                    class="rounded-xl border border-slate-100 bg-slate-50 p-3"
                  >
                    <p class="text-sm font-semibold text-slate-800">{{ usage.screen || '-' }}</p>
                    <p class="text-xs text-slate-600 mt-1">Função: {{ usage.function || '-' }}</p>
                    <p class="text-xs text-slate-600">Endpoint: {{ usage.endpoint || '-' }}</p>
                    <p class="text-xs text-slate-500">Rota: {{ usage.route || '-' }}</p>
                    <p class="text-xs text-slate-500">Arquivo: {{ usage.file || '-' }}</p>
                    <p v-if="usage.notes" class="text-xs text-slate-500 mt-1 italic">{{ usage.notes }}</p>
                  </div>
                </div>
              </div>

              <div class="grid grid-cols-1 md:grid-cols-[1fr_auto] gap-3">
                <select
                  v-model="selectedPromptModelOverride"
                  class="h-10 rounded-xl border border-slate-200 bg-white px-3 text-sm text-slate-700"
                >
                  <option value="__none__">Sem override (respeita escolha do usuário)</option>
                  <option
                    v-for="model in promptModelOptions"
                    :key="model.id"
                    :value="model.id"
                    :disabled="!model.available"
                  >
                    {{ model.label }} {{ model.available ? '' : '(indisponível)' }}
                  </option>
                </select>
                <Button variant="outline" class="rounded-full" :disabled="isPromptModelSaving" @click="savePromptModelOverride">
                  {{ isPromptModelSaving ? 'Salvando modelo...' : 'Salvar modelo padrão' }}
                </Button>
              </div>
              <Textarea
                v-model="promptEditor"
                class="min-h-[280px] rounded-2xl border border-slate-100 bg-white text-sm"
              />
              <Input
                v-model="promptNotesDraft"
                class="rounded-xl"
                placeholder="Notas internas (opcional)"
              />

              <div class="flex flex-wrap gap-2">
                <Button class="rounded-full" :disabled="isPromptSaving" @click="savePromptOverride">
                  <Save class="w-4 h-4 mr-2" />
                  {{ isPromptSaving ? 'Salvando...' : 'Salvar override' }}
                </Button>
                <Button variant="outline" class="rounded-full" :disabled="isPromptPreviewLoading" @click="loadPromptPreview">
                  <Eye class="w-4 h-4 mr-2" />
                  {{ isPromptPreviewLoading ? 'Gerando...' : 'Gerar preview' }}
                </Button>
                <Button
                  variant="ghost"
                  class="rounded-full text-rose-600 hover:text-rose-700"
                  :disabled="isPromptResetting"
                  @click="resetPromptOverride"
                >
                  <RotateCcw class="w-4 h-4 mr-2" />
                  {{ isPromptResetting ? 'Restaurando...' : 'Restaurar padrão' }}
                </Button>
              </div>

              <div class="rounded-2xl border border-slate-100 bg-slate-50 p-4 space-y-3">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Chamada de teste (input)</p>
                <Textarea
                  v-model="promptInputText"
                  class="min-h-[110px] rounded-xl border border-slate-200 bg-white text-sm"
                  placeholder="Escreva aqui a chamada para testar este prompt..."
                />
                <Button class="rounded-full" :disabled="isPromptComparing" @click="comparePromptAcrossModels">
                  {{ isPromptComparing ? 'Comparando modelos...' : 'Comparar saída em 3 modelos' }}
                </Button>
              </div>

              <div v-if="promptPreview" class="rounded-2xl border border-slate-100 bg-slate-50 p-4 space-y-2">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Preview</p>
                <pre class="whitespace-pre-wrap text-xs text-slate-700 leading-relaxed">{{ promptPreview }}</pre>
              </div>

              <div v-if="isPromptComparing" class="rounded-2xl border border-slate-100 bg-slate-50 p-6 flex items-center justify-center">
                <Spinner class="w-6 h-6" />
              </div>

              <div v-else-if="promptCompareResults.length > 0" class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
                <div
                  v-for="result in promptCompareResults"
                  :key="result.model_id"
                  class="rounded-2xl border p-4"
                  :class="result.ok ? 'border-emerald-100 bg-emerald-50/40' : 'border-rose-100 bg-rose-50/40'"
                >
                  <div class="flex items-center justify-between gap-2 mb-2">
                    <p class="text-xs font-bold text-slate-800">{{ result.model_id }}</p>
                    <Badge :variant="result.ok ? 'default' : 'destructive'">
                      {{ result.ok ? 'ok' : 'erro' }}
                    </Badge>
                  </div>
                  <p class="text-[11px] text-slate-500 mb-2">
                    {{ result.provider }} • {{ result.latency_ms || 0 }} ms • {{ result.total_tokens || 0 }} tokens
                  </p>
                  <pre
                    v-if="result.ok"
                    class="whitespace-pre-wrap text-xs text-slate-700 leading-relaxed max-h-[280px] overflow-auto"
                  >{{ result.output }}</pre>
                  <p v-else class="text-xs text-rose-700 leading-relaxed">{{ result.error || 'Falha desconhecida.' }}</p>
                </div>
              </div>
            </template>
          </CardContent>
        </Card>
      </section>
    </template>
  </div>
</template>
