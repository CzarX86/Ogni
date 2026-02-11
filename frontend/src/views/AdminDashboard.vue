<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Badge from '@/components/ui/badge.vue'
import { Spinner } from '@/components/ui/spinner'
import { useMagneticTooltip } from '@/composables/useMagneticTooltip'
import {
  Activity,
  LifeBuoy,
  ShieldCheck,
  Users,
  MessageSquareWarning,
  RefreshCcw,
  Search,
  Sparkles,
  Bot,
  MessageSquare,
  QrCode,
  CheckCircle2,
  LogOut,
  Trash2,
  Link2,
  ExternalLink,
  UserCog,
  Building2,
  CircleDollarSign,
  MailPlus,
} from 'lucide-vue-next'

interface AdminOverview {
  total_psychologists: number
  setup_pending: number
  active_subscriptions: number
  trialing_subscriptions: number
  support_pending: number
  feedback_pending: number
  feedback_total: number
}

interface PsychologistSummary {
  id: string
  name: string
  email: string
  crp: string
  setup_completed: boolean
  ai_model: string
  subscription_status: string
  subscription_plan: string
  updated_at?: string | null
  created_at?: string | null
  requires_support: boolean
}

interface AdminAuthWhatsappStatus {
  configured: boolean
  connected: boolean
  state: string
  instance_name?: string | null
  exists?: boolean
}

interface SystemHealth {
  evolution_api: {
    status: string
    last_check: any
    error?: string
  }
}

interface AccountantProfile {
  uid: string
  email?: string
  display_name?: string
  phone_number?: string
  roles: string[]
  psychologist_ids: string[]
  assignment_count: number
  disabled: boolean
  updated_at?: string | null
  created_at?: string | null
}

interface AccountantAssignment {
  id: string
  psychologist_id: string
  psychologist_name: string
  psychologist_email?: string
  accountant_uid: string
  accountant_email?: string
  accountant_name?: string
  assigned_at?: string | null
  updated_at?: string | null
  assigned_by?: string
}

interface AccountantLead {
  id: string
  name: string
  email: string
  phone?: string
  office_name?: string
  price_per_psychologist?: number
  pricing_model?: string
  services: string[]
  notes?: string
  status: string
  created_at?: string | null
}

type OnboardingFaqStatus = 'active' | 'draft' | 'suggestion' | 'archived'

interface OnboardingFaqItem {
  id: string
  step: number
  order: number
  status: OnboardingFaqStatus
  question: string
  answer: string
  aliases: string[]
  aliases_text: string
  title: string
  guidance: string
  source: string
  hit_count: number
  first_seen_at?: string | null
  last_seen_at?: string | null
  created_at?: string | null
  updated_at?: string | null
}

interface OnboardingFaqCounts {
  total: number
  active: number
  draft: number
  suggestion: number
  archived: number
}

interface OnboardingFaqStepGroup {
  step: number
  title: string
  guidance: string
  items: OnboardingFaqItem[]
  counts: OnboardingFaqCounts
}

interface OnboardingFaqBrainstormSuggestion {
  question: string
  answer: string
}

interface InventorySurfaceMeta {
  title?: string
  description?: string
  group?: string
  access?: string
  note?: string
}

interface InventorySurfaceItem {
  title: string
  description: string
  path: string
  fullUrl: string
  group: string
  access: string
  accessLabel: string
  note: string
  dynamic: boolean
}

interface InventorySurfaceGroup {
  group: string
  items: InventorySurfaceItem[]
}

type ListFilter = 'all' | 'needs_support' | 'healthy'
type SubscriptionStatus = 'active' | 'trialing' | 'past_due' | 'canceled' | 'inactive'

const router = useRouter()
const { show: showTooltip, hide: hideTooltip } = useMagneticTooltip()

const overview = ref<AdminOverview | null>(null)
const psychologists = ref<PsychologistSummary[]>([])
const subscriptionStatusDrafts = ref<Record<string, SubscriptionStatus>>({})
const authWhatsappStatus = ref<AdminAuthWhatsappStatus | null>(null)
const authWhatsappQrCode = ref<string | null>(null)
const authWhatsappPairingCode = ref<string | null>(null)
const systemHealth = ref<SystemHealth | null>(null)
const accountants = ref<AccountantProfile[]>([])
const accountantAssignments = ref<AccountantAssignment[]>([])
const accountantLeads = ref<AccountantLead[]>([])
const search = ref('')
const listFilter = ref<ListFilter>('all')
const selectedPsychologistId = ref('')
const selectedAccountantUid = ref('')
const manualAccountantEmail = ref('')
const onboardingFaqSteps = ref<OnboardingFaqStepGroup[]>([])
const onboardingFaqSelectedStep = ref(1)
const onboardingFaqStatusFilter = ref<'all' | OnboardingFaqStatus>('all')
const onboardingFaqIncludeArchived = ref(false)
const onboardingFaqLoading = ref(false)
const onboardingFaqRefreshing = ref(false)
const onboardingFaqCreating = ref(false)
const onboardingFaqBrainstormBusy = ref(false)
const onboardingFaqItemBusy = ref<Record<string, boolean>>({})
const onboardingFaqBrainstormGoal = ref('')
const onboardingFaqBrainstormCount = ref(5)
const onboardingFaqBrainstormModelId = ref('deepseek-chat')
const onboardingFaqBrainstormSuggestions = ref<OnboardingFaqBrainstormSuggestion[]>([])
const onboardingFaqNew = ref<{
  step: number
  status: OnboardingFaqStatus
  question: string
  answer: string
  aliases_text: string
  source: string
}>({
  step: 1,
  status: 'draft',
  question: '',
  answer: '',
  aliases_text: '',
  source: 'manual',
})

const isLoading = ref(true)
const isRefreshing = ref(false)
const actionLoading = ref<Record<string, boolean>>({})
const isAuthWhatsappBusy = ref(false)
const isAssigningAccountant = ref(false)
const isUpsertingAccountantClaims = ref(false)
const removingAssignmentForPsychologist = ref<string | null>(null)

const subscriptionStatusOptions: Array<{ value: SubscriptionStatus; label: string }> = [
  { value: 'active', label: 'Ativa' },
  { value: 'trialing', label: 'Trial' },
  { value: 'past_due', label: 'Inadimplente' },
  { value: 'canceled', label: 'Cancelada' },
  { value: 'inactive', label: 'Inativa' },
]

const onboardingFaqStatusOptions: Array<{ value: OnboardingFaqStatus; label: string }> = [
  { value: 'active', label: 'Ativa' },
  { value: 'draft', label: 'Draft' },
  { value: 'suggestion', label: 'Sugestão' },
  { value: 'archived', label: 'Arquivada' },
]

const onboardingStepFallbackTitles: Record<number, string> = {
  1: 'Boas-vindas',
  2: 'Perfil Profissional',
  3: 'Disponibilidade da Agenda',
  4: 'Modelo de IA',
  5: 'Conexão com WhatsApp',
}

const onboardingFaqModelOptions: Array<{ id: string; label: string }> = [
  { id: 'deepseek-chat', label: 'DeepSeek Chat' },
  { id: 'gpt-4o-mini', label: 'OpenAI GPT-4o Mini' },
  { id: 'gpt-4o', label: 'OpenAI GPT-4o' },
]

const metricCards = computed(() => {
  return [
    {
      id: 'total',
      label: 'Psicólogos cadastrados',
      value: overview.value?.total_psychologists ?? 0,
      icon: Users,
      tone: 'text-slate-900 bg-slate-100',
    },
    {
      id: 'support',
      label: 'Precisam de suporte',
      value: overview.value?.support_pending ?? 0,
      icon: LifeBuoy,
      tone: 'text-amber-700 bg-amber-100',
    },
    {
      id: 'active',
      label: 'Assinaturas ativas',
      value: overview.value?.active_subscriptions ?? 0,
      icon: ShieldCheck,
      tone: 'text-emerald-700 bg-emerald-100',
    },
    {
      id: 'feedback',
      label: 'Feedback pendente',
      value: overview.value?.feedback_pending ?? 0,
      icon: MessageSquareWarning,
      tone: 'text-indigo-700 bg-indigo-100',
    },
  ]
})

const appOrigin = computed(() => {
  if (typeof window === 'undefined') return ''
  return window.location.origin
})

const routePathToTemplate = (path: string) => {
  const normalized = path.startsWith('/') ? path : `/${path}`
  return normalized.replace(/:([a-zA-Z0-9_]+)/g, '{$1}')
}

const readInventoryMeta = (rawMeta: unknown): InventorySurfaceMeta | null => {
  if (!rawMeta || typeof rawMeta !== 'object') return null
  const metaRecord = rawMeta as Record<string, unknown>
  const rawInventory = metaRecord.inventory
  if (!rawInventory || typeof rawInventory !== 'object') return null
  const inv = rawInventory as Record<string, unknown>
  return {
    title: typeof inv.title === 'string' ? inv.title : undefined,
    description: typeof inv.description === 'string' ? inv.description : undefined,
    group: typeof inv.group === 'string' ? inv.group : undefined,
    access: typeof inv.access === 'string' ? inv.access : undefined,
    note: typeof inv.note === 'string' ? inv.note : undefined,
  }
}

const inventoryAccessLabel = (value: string) => {
  const normalized = value.trim().toLowerCase()
  if (normalized === 'public') return 'Público'
  if (normalized === 'owner') return 'Apenas owner'
  if (normalized === 'auth') return 'Autenticado'
  return 'Especial'
}

const inventoryAccessBadgeVariant = (value: string) => {
  const normalized = value.trim().toLowerCase()
  if (normalized === 'public') return 'default'
  return 'secondary'
}

const inventorySurfaces = computed<InventorySurfaceItem[]>(() => {
  return router
    .getRoutes()
    .map((route) => {
      const inventoryMeta = readInventoryMeta(route.meta)
      if (!inventoryMeta) return null

      const path = route.path.startsWith('/') ? route.path : `/${route.path}`
      const pathTemplate = routePathToTemplate(path)
      const dynamic = path.includes(':')
      const fallbackAccess = route.meta?.public === true ? 'public' : route.meta?.requiresAuth === true ? 'auth' : 'special'
      const access = (inventoryMeta.access || fallbackAccess).trim().toLowerCase()
      const fullUrl = appOrigin.value ? `${appOrigin.value}${pathTemplate}` : pathTemplate

      return {
        title: (inventoryMeta.title || String(route.name || pathTemplate)).trim(),
        description: (inventoryMeta.description || 'Superfície mapeada no inventário administrativo.').trim(),
        path: pathTemplate,
        fullUrl,
        group: (inventoryMeta.group || 'Outros').trim(),
        access,
        accessLabel: inventoryAccessLabel(access),
        note: (inventoryMeta.note || '').trim(),
        dynamic,
      } satisfies InventorySurfaceItem
    })
    .filter((item): item is InventorySurfaceItem => item !== null)
    .sort((a, b) => a.path.localeCompare(b.path, 'pt-BR'))
})

const inventorySurfaceGroups = computed<InventorySurfaceGroup[]>(() => {
  const grouped = new Map<string, InventorySurfaceItem[]>()
  for (const item of inventorySurfaces.value) {
    const current = grouped.get(item.group)
    if (current) {
      current.push(item)
    } else {
      grouped.set(item.group, [item])
    }
  }

  return Array.from(grouped.entries())
    .map(([group, items]) => ({
      group,
      items: items.sort((a, b) => a.title.localeCompare(b.title, 'pt-BR')),
    }))
    .sort((a, b) => a.group.localeCompare(b.group, 'pt-BR'))
})

const filteredPsychologists = computed(() => {
  const term = search.value.trim().toLowerCase()

  return psychologists.value.filter((p) => {
    const matchesSearch = !term || `${p.name} ${p.email} ${p.id}`.toLowerCase().includes(term)
    if (!matchesSearch) return false

    if (listFilter.value === 'needs_support') return p.requires_support
    if (listFilter.value === 'healthy') return !p.requires_support
    return true
  })
})

const supportQueue = computed(() => {
  return psychologists.value.filter((p) => p.requires_support).slice(0, 6)
})

const availableAccountants = computed(() => {
  return accountants.value.filter((item) => !item.disabled)
})

const assignmentByPsychologistId = computed<Record<string, AccountantAssignment>>(() => {
  return accountantAssignments.value.reduce((acc, item) => {
    acc[item.psychologist_id] = item
    return acc
  }, {} as Record<string, AccountantAssignment>)
})

const onboardingFaqSelectedGroup = computed<OnboardingFaqStepGroup>(() => {
  const group = onboardingFaqSteps.value.find((item) => item.step === onboardingFaqSelectedStep.value)
  if (group) return group
  return {
    step: onboardingFaqSelectedStep.value,
    title: onboardingStepFallbackTitles[onboardingFaqSelectedStep.value] || `Etapa ${onboardingFaqSelectedStep.value}`,
    guidance: '',
    items: [],
    counts: { total: 0, active: 0, draft: 0, suggestion: 0, archived: 0 },
  }
})

const onboardingFaqFilteredItems = computed(() => {
  const items = onboardingFaqSelectedGroup.value.items
  if (onboardingFaqStatusFilter.value === 'all') return items
  return items.filter((item) => item.status === onboardingFaqStatusFilter.value)
})

const isAuthWhatsappConfigured = computed(() => authWhatsappStatus.value?.configured === true)
const isAuthWhatsappConnected = computed(() => authWhatsappStatus.value?.connected === true)
const authWhatsappStateLabel = computed(() => {
  if (!authWhatsappStatus.value) return 'Carregando'
  if (!authWhatsappStatus.value.configured) return 'Não configurado'
  if (authWhatsappStatus.value.connected) return 'Conectado'
  return 'Desconectado'
})

const actionKey = (id: string, action: string) => `${id}:${action}`
const isActionBusy = (id: string, action: string) => actionLoading.value[actionKey(id, action)] === true

const fetchOverview = async () => {
  overview.value = await api.get('/admin/overview')
}

const fetchPsychologists = async () => {
  const data = await api.get('/admin/psychologists', { params: { limit: 250 } })
  psychologists.value = data
  subscriptionStatusDrafts.value = Object.fromEntries(
    psychologists.value.map((person) => [person.id, normalizeSubscriptionStatus(person.subscription_status)])
  ) as Record<string, SubscriptionStatus>
}

const fetchAccountants = async () => {
  const data = await api.get('/admin/accountants')
  accountants.value = data
}

const fetchAccountantAssignments = async () => {
  const data = await api.get('/admin/accountants/assignments')
  accountantAssignments.value = data
}

const fetchAccountantLeads = async () => {
  const data = await api.get('/admin/accountants/leads', { params: { limit: 50 } })
  accountantLeads.value = data
}

const normalizeOnboardingFaqStatus = (value: string): OnboardingFaqStatus => {
  const normalized = (value || '').trim().toLowerCase()
  if (normalized === 'active') return 'active'
  if (normalized === 'suggestion') return 'suggestion'
  if (normalized === 'archived') return 'archived'
  return 'draft'
}

const aliasesFromText = (raw: string): string[] => {
  const chunks = (raw || '')
    .split(/[\n,;]+/)
    .map((item) => item.trim())
    .filter(Boolean)
  return chunks.filter((value, index) => chunks.indexOf(value) === index)
}

const aliasesToText = (values: string[]): string => values.join(', ')

const sanitizeOnboardingFaqItem = (raw: any, stepFallback: number, titleFallback: string, guidanceFallback: string): OnboardingFaqItem => {
  const aliases = Array.isArray(raw?.aliases)
    ? raw.aliases.map((alias: any) => String(alias || '').trim()).filter(Boolean)
    : []

  return {
    id: String(raw?.id || ''),
    step: Number.parseInt(String(raw?.step ?? stepFallback), 10) || stepFallback,
    order: Number.parseInt(String(raw?.order ?? 0), 10) || 0,
    status: normalizeOnboardingFaqStatus(String(raw?.status || 'draft')),
    question: String(raw?.question || '').trim(),
    answer: String(raw?.answer || '').trim(),
    aliases,
    aliases_text: aliasesToText(aliases),
    title: String(raw?.title || titleFallback).trim() || titleFallback,
    guidance: String(raw?.guidance || guidanceFallback).trim() || guidanceFallback,
    source: String(raw?.source || 'manual').trim() || 'manual',
    hit_count: Number.parseInt(String(raw?.hit_count ?? 0), 10) || 0,
    first_seen_at: raw?.first_seen_at ? String(raw.first_seen_at) : null,
    last_seen_at: raw?.last_seen_at ? String(raw.last_seen_at) : null,
    created_at: raw?.created_at ? String(raw.created_at) : null,
    updated_at: raw?.updated_at ? String(raw.updated_at) : null,
  }
}

const fetchOnboardingFaq = async (refresh = false) => {
  if (refresh) onboardingFaqRefreshing.value = true
  else onboardingFaqLoading.value = true
  try {
    const data: any = await api.get('/admin/onboarding-faq', {
      params: { include_archived: onboardingFaqIncludeArchived.value },
    })

    const rawSteps = Array.isArray(data?.steps) ? data.steps : []
    onboardingFaqSteps.value = rawSteps.map((raw: any, index: number) => {
      const step = Number.parseInt(String(raw?.step ?? index + 1), 10) || index + 1
      const title = String(raw?.title || onboardingStepFallbackTitles[step] || `Etapa ${step}`).trim()
      const guidance = String(raw?.guidance || '').trim()
      const rawItems = Array.isArray(raw?.items) ? raw.items : []
      const items = rawItems
        .map((item: any) => sanitizeOnboardingFaqItem(item, step, title, guidance))
        .filter((item: OnboardingFaqItem) => item.id && item.question)
        .sort((a: OnboardingFaqItem, b: OnboardingFaqItem) => a.order - b.order)

      const countsRaw = raw?.counts || {}
      const counts: OnboardingFaqCounts = {
        total: Number.parseInt(String(countsRaw.total ?? items.length), 10) || items.length,
        active: Number.parseInt(String(countsRaw.active ?? 0), 10) || 0,
        draft: Number.parseInt(String(countsRaw.draft ?? 0), 10) || 0,
        suggestion: Number.parseInt(String(countsRaw.suggestion ?? 0), 10) || 0,
        archived: Number.parseInt(String(countsRaw.archived ?? 0), 10) || 0,
      }

      return {
        step,
        title,
        guidance,
        items,
        counts,
      }
    }).sort((a: OnboardingFaqStepGroup, b: OnboardingFaqStepGroup) => a.step - b.step)

    if (!onboardingFaqSteps.value.find((item) => item.step === onboardingFaqSelectedStep.value)) {
      onboardingFaqSelectedStep.value = onboardingFaqSteps.value[0]?.step || 1
    }
    onboardingFaqNew.value.step = onboardingFaqSelectedStep.value
  } finally {
    onboardingFaqLoading.value = false
    onboardingFaqRefreshing.value = false
  }
}

const onboardingFaqStatusBadgeVariant = (status: OnboardingFaqStatus) => {
  if (status === 'active') return 'default'
  if (status === 'archived') return 'secondary'
  return 'secondary'
}

const onboardingFaqStatusLabel = (status: OnboardingFaqStatus) => {
  const option = onboardingFaqStatusOptions.find((item) => item.value === status)
  return option?.label || status
}

const onboardingFaqBusy = (itemId: string) => onboardingFaqItemBusy.value[itemId] === true

const saveOnboardingFaqItem = async (item: OnboardingFaqItem) => {
  const question = item.question.trim()
  const answer = item.answer.trim()
  if (!question) {
    toast.error('A pergunta não pode ficar vazia.')
    return
  }
  if (item.status === 'active' && !answer) {
    toast.error('Perguntas ativas precisam de resposta preenchida.')
    return
  }

  try {
    onboardingFaqItemBusy.value[item.id] = true
    await api.put(`/admin/onboarding-faq/${item.id}`, {
      step: item.step,
      order: item.order,
      status: item.status,
      question,
      answer,
      aliases: aliasesFromText(item.aliases_text),
      title: item.title,
      guidance: item.guidance,
      source: item.source || 'manual',
    })
    toast.success('Item do FAQ atualizado.')
    await fetchOnboardingFaq(true)
  } catch (error: any) {
    console.error('Failed to save onboarding FAQ item:', error)
    toast.error(error?.message || 'Falha ao atualizar item do FAQ.')
  } finally {
    onboardingFaqItemBusy.value[item.id] = false
  }
}

const archiveOnboardingFaqItem = async (item: OnboardingFaqItem) => {
  const originalStatus = item.status
  item.status = 'archived'
  await saveOnboardingFaqItem(item)
  item.status = originalStatus
}

const promoteOnboardingFaqSuggestion = async (item: OnboardingFaqItem) => {
  if (!item.answer.trim()) {
    toast.error('Preencha a resposta antes de promover para FAQ ativa.')
    return
  }
  const originalStatus = item.status
  item.status = 'active'
  await saveOnboardingFaqItem(item)
  item.status = originalStatus
}

const createOnboardingFaqItem = async () => {
  const question = onboardingFaqNew.value.question.trim()
  const answer = onboardingFaqNew.value.answer.trim()
  if (!question) {
    toast.error('Informe a pergunta para criar um item no FAQ.')
    return
  }
  if (onboardingFaqNew.value.status === 'active' && !answer) {
    toast.error('Perguntas ativas precisam de resposta.')
    return
  }

  try {
    onboardingFaqCreating.value = true
    await api.post('/admin/onboarding-faq', {
      step: onboardingFaqNew.value.step,
      status: onboardingFaqNew.value.status,
      question,
      answer,
      aliases: aliasesFromText(onboardingFaqNew.value.aliases_text),
      source: onboardingFaqNew.value.source || 'manual',
    })
    toast.success('Pergunta criada no FAQ do onboarding.')
    onboardingFaqNew.value.question = ''
    onboardingFaqNew.value.answer = ''
    onboardingFaqNew.value.aliases_text = ''
    await fetchOnboardingFaq(true)
  } catch (error: any) {
    console.error('Failed to create onboarding FAQ item:', error)
    toast.error(error?.message || 'Falha ao criar pergunta no FAQ.')
  } finally {
    onboardingFaqCreating.value = false
  }
}

const refreshOnboardingFaq = async () => {
  try {
    await fetchOnboardingFaq(true)
    toast.success('FAQ do onboarding atualizado.')
  } catch (error: any) {
    console.error('Failed to refresh onboarding FAQ:', error)
    toast.error(error?.message || 'Falha ao atualizar FAQ do onboarding.')
  }
}

const toggleOnboardingFaqArchived = async () => {
  try {
    onboardingFaqIncludeArchived.value = !onboardingFaqIncludeArchived.value
    await fetchOnboardingFaq(true)
  } catch (error: any) {
    console.error('Failed to toggle archived onboarding FAQ items:', error)
    toast.error(error?.message || 'Falha ao alternar itens arquivados.')
  }
}

const runOnboardingFaqBrainstorm = async () => {
  try {
    onboardingFaqBrainstormBusy.value = true
    const data: any = await api.post('/admin/onboarding-faq/brainstorm', {
      step: onboardingFaqSelectedStep.value,
      count: onboardingFaqBrainstormCount.value,
      goal: onboardingFaqBrainstormGoal.value,
      model_id: onboardingFaqBrainstormModelId.value,
      existing_questions: onboardingFaqSelectedGroup.value.items.map((item) => item.question).slice(0, 80),
    })
    onboardingFaqBrainstormSuggestions.value = Array.isArray(data?.suggestions)
      ? data.suggestions
          .map((item: any) => ({
            question: String(item?.question || '').trim(),
            answer: String(item?.answer || '').trim(),
          }))
          .filter((item: OnboardingFaqBrainstormSuggestion) => item.question)
      : []
    if (onboardingFaqBrainstormSuggestions.value.length === 0) {
      toast.info('A IA não retornou sugestões válidas nesta tentativa.')
    } else {
      toast.success(`${onboardingFaqBrainstormSuggestions.value.length} sugestões geradas.`)
    }
  } catch (error: any) {
    console.error('Failed to brainstorm onboarding FAQ:', error)
    toast.error(error?.message || 'Falha ao gerar brainstorming.')
  } finally {
    onboardingFaqBrainstormBusy.value = false
  }
}

const addBrainstormSuggestionAsDraft = async (suggestion: OnboardingFaqBrainstormSuggestion, index: number) => {
  if (!suggestion.question) {
    return
  }
  try {
    onboardingFaqBrainstormBusy.value = true
    await api.post('/admin/onboarding-faq', {
      step: onboardingFaqSelectedStep.value,
      status: 'draft',
      question: suggestion.question,
      answer: suggestion.answer,
      aliases: [],
      source: 'brainstorm_ai',
    })
    onboardingFaqBrainstormSuggestions.value.splice(index, 1)
    toast.success('Sugestão adicionada como draft.')
    await fetchOnboardingFaq(true)
  } catch (error: any) {
    console.error('Failed to add brainstorm suggestion:', error)
    toast.error(error?.message || 'Falha ao adicionar sugestão.')
  } finally {
    onboardingFaqBrainstormBusy.value = false
  }
}

const fetchAuthWhatsappStatus = async () => {
  authWhatsappStatus.value = await api.get('/admin/whatsapp/auth-instance/status')
}

const fetchSystemHealth = async () => {
  systemHealth.value = await api.get('/admin/system-health')
}

const runManualSystemCheck = async () => {
  try {
    isRefreshing.value = true
    await api.post('/admin/whatsapp/auth-instance/status/refresh', {}) // Presume-se um endpoint de refresh se existir, ou apenas re-fetch do status
    await fetchSystemHealth()
    toast.success('Status do sistema atualizado.')
  } catch (error: any) {
    console.error('Failed to refresh system status:', error)
    toast.error('Erro ao atualizar status do sistema.')
  } finally {
    isRefreshing.value = false
  }
}

const fetchData = async (refresh = false) => {
  try {
    if (refresh) isRefreshing.value = true
    else isLoading.value = true

    await Promise.all([
      fetchOverview(),
      fetchPsychologists(),
      fetchAuthWhatsappStatus(),
      fetchSystemHealth(),
      fetchAccountants(),
      fetchAccountantAssignments(),
      fetchAccountantLeads(),
      fetchOnboardingFaq(refresh),
    ])

    if (!selectedPsychologistId.value && psychologists.value.length > 0) {
      selectedPsychologistId.value = psychologists.value[0]?.id || ''
    }
  } catch (error: any) {
    console.error('Failed to load admin dashboard:', error)
    toast.error(error?.message || 'Erro ao carregar dashboard admin.')
  } finally {
    isLoading.value = false
    isRefreshing.value = false
  }
}

const upsertAccountantClaims = async () => {
  if (!manualAccountantEmail.value.trim()) {
    toast.error('Informe o e-mail do contador.')
    return
  }
  try {
    isUpsertingAccountantClaims.value = true
    await api.post('/admin/accountants/claims/upsert', {
      email: manualAccountantEmail.value.trim().toLowerCase(),
      mode: 'append',
    })
    toast.success('Claims de contador aplicadas com sucesso.')
    await fetchData(true)
  } catch (error: any) {
    console.error('Failed to upsert accountant claims:', error)
    toast.error(error?.message || 'Falha ao aplicar claims de contador.')
  } finally {
    isUpsertingAccountantClaims.value = false
  }
}

const assignAccountant = async () => {
  if (!selectedPsychologistId.value) {
    toast.error('Selecione um psicólogo para realizar o vínculo.')
    return
  }

  if (!selectedAccountantUid.value && !manualAccountantEmail.value.trim()) {
    toast.error('Selecione um contador ou informe o e-mail dele.')
    return
  }

  try {
    isAssigningAccountant.value = true
    await api.post('/admin/accountants/assign', {
      psychologist_id: selectedPsychologistId.value,
      accountant_uid: selectedAccountantUid.value || undefined,
      accountant_email: selectedAccountantUid.value ? undefined : manualAccountantEmail.value.trim().toLowerCase(),
    })
    toast.success('Vínculo contador-psicólogo realizado.')
    if (!selectedAccountantUid.value) {
      manualAccountantEmail.value = ''
    }
    await fetchData(true)
  } catch (error: any) {
    console.error('Failed to assign accountant:', error)
    toast.error(error?.message || 'Falha ao vincular contador ao psicólogo.')
  } finally {
    isAssigningAccountant.value = false
  }
}

const removeAssignment = async (psychologistId: string) => {
  if (!window.confirm('Deseja remover o vínculo deste psicólogo com o contador atual?')) {
    return
  }
  try {
    removingAssignmentForPsychologist.value = psychologistId
    await api.delete(`/admin/accountants/assignments/${psychologistId}`)
    toast.success('Vínculo removido com sucesso.')
    await fetchData(true)
  } catch (error: any) {
    console.error('Failed to remove accountant assignment:', error)
    toast.error(error?.message || 'Falha ao remover vínculo do contador.')
  } finally {
    removingAssignmentForPsychologist.value = null
  }
}

const prefillAccountantLead = (lead: AccountantLead) => {
  manualAccountantEmail.value = lead.email || ''
  selectedAccountantUid.value = ''
  toast.info('Lead carregado no formulário de vinculação.')
}

const connectAuthWhatsapp = async () => {
  try {
    isAuthWhatsappBusy.value = true
    const res: any = await api.post('/admin/whatsapp/auth-instance/connect', {})
    authWhatsappQrCode.value = res?.base64 || null
    authWhatsappPairingCode.value = res?.pairingCode || res?.code || null
    await fetchAuthWhatsappStatus()

    if (res?.connected) {
      toast.success('WhatsApp de autenticação já está conectado.')
    } else if (res?.base64) {
      toast.info('QR Code gerado. Escaneie com o WhatsApp da plataforma.')
    } else if (res?.pairingCode || res?.code) {
      toast.info('Pairing code disponível para conexão.')
    } else {
      const rawDetail = res?.raw ? JSON.stringify(res.raw).slice(0, 180) : ''
      toast.info(rawDetail ? `Conexão iniciada sem QR. Detalhe: ${rawDetail}` : 'Conexão iniciada sem QR imediato.')
    }
  } catch (error: any) {
    console.error('Failed to connect auth WhatsApp:', error)
    toast.error(error?.response?.data?.detail || error?.message || 'Falha ao conectar WhatsApp de autenticação.')
  } finally {
    isAuthWhatsappBusy.value = false
  }
}

const disconnectAuthWhatsapp = async () => {
  try {
    isAuthWhatsappBusy.value = true
    await api.post('/admin/whatsapp/auth-instance/disconnect', {})
    authWhatsappQrCode.value = null
    authWhatsappPairingCode.value = null
    await fetchAuthWhatsappStatus()
    toast.success('WhatsApp de autenticação desconectado.')
  } catch (error: any) {
    console.error('Failed to disconnect auth WhatsApp:', error)
    toast.error(error?.message || 'Falha ao desconectar WhatsApp de autenticação.')
  } finally {
    isAuthWhatsappBusy.value = false
  }
}

const refreshAuthWhatsapp = async () => {
  try {
    isAuthWhatsappBusy.value = true
    await fetchAuthWhatsappStatus()
    toast.success('Status do WhatsApp atualizado.')
  } catch (error: any) {
    console.error('Failed to refresh auth WhatsApp status:', error)
    toast.error(error?.message || 'Falha ao atualizar status do WhatsApp.')
  } finally {
    isAuthWhatsappBusy.value = false
  }
}

const runSupportAction = async (id: string, action: string, request: () => Promise<any>, successMessage: string) => {
  const key = actionKey(id, action)
  try {
    actionLoading.value[key] = true
    await request()
    toast.success(successMessage)
    await fetchData(true)
  } catch (error: any) {
    console.error(`Failed to run support action (${action}):`, error)
    toast.error(error?.message || 'Falha ao executar ação de suporte.')
  } finally {
    actionLoading.value[key] = false
  }
}

const grantAccess = (id: string) => {
  return runSupportAction(
    id,
    'grant-access',
    () => api.post(`/admin/psychologists/${id}/support/grant-access`, {}),
    'Acesso liberado com sucesso.'
  )
}

const activateSubscription = (id: string) => {
  return setSubscriptionStatus(id, 'active')
}

const completeOnboarding = (id: string) => {
  return runSupportAction(
    id,
    'complete-onboarding',
    () => api.post(`/admin/psychologists/${id}/support/complete-onboarding`, {}),
    'Onboarding marcado como concluído.'
  )
}

const resetUI = (id: string) => {
  return runSupportAction(
    id,
    'reset-ui',
    () => api.post(`/admin/psychologists/${id}/support/reset-ui`, {}),
    'Preferências de interface resetadas.'
  )
}

const normalizeSubscriptionStatus = (status: string): SubscriptionStatus => {
  const normalized = (status || 'inactive').toLowerCase()
  if (normalized === 'active') return 'active'
  if (normalized === 'trialing') return 'trialing'
  if (normalized === 'past_due') return 'past_due'
  if (normalized === 'canceled') return 'canceled'
  return 'inactive'
}

const subscriptionStatusLabel = (status: string) => {
  const normalized = normalizeSubscriptionStatus(status)
  const option = subscriptionStatusOptions.find((item) => item.value === normalized)
  return option?.label || normalized
}

const getDraftSubscriptionStatus = (person: PsychologistSummary): SubscriptionStatus => {
  return subscriptionStatusDrafts.value[person.id] || normalizeSubscriptionStatus(person.subscription_status)
}

const setDraftSubscriptionStatus = (id: string, status: string) => {
  subscriptionStatusDrafts.value[id] = normalizeSubscriptionStatus(status)
}

const setSubscriptionStatus = (id: string, status: SubscriptionStatus) => {
  return runSupportAction(
    id,
    'set-subscription',
    () => api.post(`/admin/psychologists/${id}/support/set-subscription`, { status }),
    `Status da assinatura atualizado para "${subscriptionStatusLabel(status)}".`
  )
}

const applyDraftSubscriptionStatus = (person: PsychologistSummary) => {
  const nextStatus = getDraftSubscriptionStatus(person)
  if (nextStatus === normalizeSubscriptionStatus(person.subscription_status)) {
    return Promise.resolve()
  }
  return setSubscriptionStatus(person.id, nextStatus)
}

const deletePsychologistAccount = (person: PsychologistSummary) => {
  const typed = window.prompt(
    `Para remover a conta de ${person.name}, digite EXCLUIR.\nEssa ação remove perfil e acesso de login.`
  )
  if (typed !== 'EXCLUIR') {
    toast.info('Remoção cancelada.')
    return Promise.resolve()
  }

  return runSupportAction(
    person.id,
    'delete-account',
    () => api.delete(`/admin/psychologists/${person.id}`),
    'Conta removida com sucesso.'
  )
}

const copyInventorySurfaceUrl = async (item: InventorySurfaceItem) => {
  if (typeof navigator === 'undefined' || !navigator.clipboard) {
    toast.error('Clipboard indisponível neste navegador.')
    return
  }
  try {
    await navigator.clipboard.writeText(item.fullUrl)
    toast.success('URL copiada para a área de transferência.')
  } catch (error: any) {
    console.error('Failed to copy inventory URL:', error)
    toast.error(error?.message || 'Falha ao copiar URL.')
  }
}

const openInventorySurface = (item: InventorySurfaceItem) => {
  if (item.dynamic) {
    toast.info('Essa rota exige parâmetro. Copie a URL e substitua os campos em chaves.')
    return
  }
  window.open(item.fullUrl, '_blank', 'noopener,noreferrer')
}

const formatDate = (value?: any) => {
  if (!value) return '-'
  
  let date: Date
  
  // Se for um objeto do Firestore { seconds, nanoseconds }
  if (value && typeof value === 'object' && 'seconds' in value) {
    date = new Date(value.seconds * 1000)
  } else {
    // Se for string ISO ou outro formato
    date = new Date(value)
  }

  if (Number.isNaN(date.getTime())) return '-'
  
  return date.toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

const subscriptionBadgeVariant = (status: string) => {
  const normalized = normalizeSubscriptionStatus(status)
  if (normalized === 'active' || normalized === 'trialing') return 'default'
  if (normalized === 'past_due') return 'destructive'
  return 'secondary'
}

onMounted(() => {
  fetchData()
})

watch(
  () => onboardingFaqSelectedStep.value,
  (step) => {
    onboardingFaqNew.value.step = step
  }
)
</script>

<template>
  <main class="flex-1 flex flex-col gap-6 w-full">
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div>
        <h2 class="text-3xl font-bold text-slate-900 tracking-tight">Dashboard SaaS</h2>
        <p class="text-slate-500 text-sm mt-1">Visão administrativa de operação, acessos e suporte.</p>
      </div>

      <div class="flex items-center gap-3">
        <Button variant="outline" class="rounded-full" @click="router.push('/admin/orb')">
          <Sparkles class="w-4 h-4 mr-2" />
          Orb Studio
        </Button>
        <Button variant="outline" class="rounded-full" @click="router.push('/curator')">
          <Bot class="w-4 h-4 mr-2" />
          Curadoria
        </Button>
        <Button variant="neu" class="rounded-full bg-slate-900 text-white" :disabled="isRefreshing" @click="fetchData(true)">
          <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': isRefreshing }" />
          Atualizar
        </Button>
      </div>
    </header>

    <div v-if="isLoading" class="py-20 flex justify-center">
      <Spinner class="w-8 h-8" />
    </div>

    <template v-else>
      <section class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <Card v-for="metric in metricCards" :key="metric.id" class="rounded-3xl border-none shadow-sm">
          <CardContent class="p-6">
            <div class="flex items-start justify-between gap-4">
              <div>
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">{{ metric.label }}</p>
                <p class="text-3xl font-black text-slate-900 mt-2">{{ metric.value }}</p>
              </div>
              <div :class="['w-10 h-10 rounded-2xl flex items-center justify-center', metric.tone]">
                <component :is="metric.icon" class="w-5 h-5" />
              </div>
            </div>
          </CardContent>
        </Card>
      </section>

      <section>
        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
              <div>
                <CardTitle class="text-xl">Inventário de superfícies especiais</CardTitle>
                <CardDescription>
                  Mapa de tudo que está fora do fluxo padrão da aplicação (público, admin e sandbox).
                </CardDescription>
              </div>
              <Badge variant="secondary">{{ inventorySurfaces.length }} itens</Badge>
            </div>
          </CardHeader>
          <CardContent class="space-y-4">
            <div v-if="inventorySurfaceGroups.length === 0" class="rounded-2xl border border-dashed border-slate-200 p-6 text-sm text-slate-500">
              Nenhuma superfície especial cadastrada no inventário.
            </div>

            <div v-for="group in inventorySurfaceGroups" :key="group.group" class="space-y-2">
              <div class="flex items-center justify-between gap-2">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">{{ group.group }}</p>
                <Badge variant="secondary">{{ group.items.length }}</Badge>
              </div>

              <div class="space-y-2">
                <div
                  v-for="item in group.items"
                  :key="`${group.group}:${item.path}`"
                  class="rounded-2xl border border-slate-100 bg-slate-50/50 p-4 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3"
                >
                  <div class="space-y-1">
                    <p class="font-semibold text-slate-900 text-sm">{{ item.title }}</p>
                    <p class="text-xs text-slate-600">{{ item.description }}</p>
                    <p class="text-xs text-slate-500 break-all"><code>{{ item.fullUrl }}</code></p>
                    <p v-if="item.note" class="text-xs text-amber-700">{{ item.note }}</p>
                  </div>

                  <div class="flex flex-wrap items-center gap-2">
                    <Badge :variant="inventoryAccessBadgeVariant(item.access)">
                      {{ item.accessLabel }}
                    </Badge>
                    <Button size="sm" variant="outline" class="rounded-full" @click="copyInventorySurfaceUrl(item)">
                      <Link2 class="w-3.5 h-3.5 mr-1" />
                      Copiar URL
                    </Button>
                    <Button size="sm" class="rounded-full" :disabled="item.dynamic" @click="openInventorySurface(item)">
                      <ExternalLink class="w-3.5 h-3.5 mr-1" />
                      {{ item.dynamic ? 'Requer parâmetro' : 'Abrir' }}
                    </Button>
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </section>

      <section>
        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <div class="flex items-center justify-between gap-3">
              <div>
                <CardTitle class="text-xl">Status do Sistema</CardTitle>
                <CardDescription>Monitoramento automático da saúde da plataforma.</CardDescription>
              </div>
              <Button variant="ghost" size="sm" class="rounded-full" :disabled="isRefreshing" @click="runManualSystemCheck">
                <RefreshCcw class="w-3.5 h-3.5 mr-2" :class="{ 'animate-spin': isRefreshing }" />
                Verificar agora
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div class="p-4 rounded-2xl border border-slate-100 bg-slate-50/70">
                <div class="flex items-center gap-3 mb-2">
                  <div :class="[
                    'w-3 h-3 rounded-full',
                    systemHealth?.evolution_api?.status === 'up' ? 'bg-emerald-500' :
                    systemHealth?.evolution_api?.status === 'warning' ? 'bg-amber-500' :
                    'bg-red-500'
                  ]"></div>
                  <p class="font-semibold text-sm">Evolution API</p>
                </div>
                <p class="text-xs text-slate-600 mb-1">
                  Último check: {{ formatDate(systemHealth?.evolution_api?.last_check) }}
                </p>
                <p v-if="systemHealth?.evolution_api?.error" class="text-xs text-red-600">
                  {{ systemHealth.evolution_api.error }}
                </p>
                <p v-else class="text-xs text-emerald-600">
                  API funcionando normalmente
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </section>

      <section>
        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <div class="flex items-center justify-between gap-3">
              <div>
                <CardTitle class="text-xl">WhatsApp de Autenticação (OTP)</CardTitle>
                <CardDescription>
                  Instância da plataforma usada para enviar códigos de login/cadastro via WhatsApp.
                </CardDescription>
              </div>
              <Badge :variant="isAuthWhatsappConnected ? 'default' : 'secondary'">
                {{ authWhatsappStateLabel }}
              </Badge>
            </div>
          </CardHeader>
          <CardContent class="grid grid-cols-1 md:grid-cols-[280px_1fr] gap-6">
            <div class="rounded-2xl border border-slate-100 bg-slate-50/70 min-h-[220px] flex items-center justify-center">
              <div v-if="isAuthWhatsappConnected" class="text-center text-emerald-700">
                <CheckCircle2 class="w-14 h-14 mx-auto mb-2" />
                <p class="font-bold text-sm">Instância conectada</p>
              </div>
              <div v-else-if="authWhatsappQrCode" class="p-4 bg-white rounded-2xl border border-slate-100">
                <img :src="authWhatsappQrCode" alt="QR Code WhatsApp Auth" class="w-52 h-52 object-contain" />
              </div>
              <div v-else class="text-center text-slate-500">
                <QrCode class="w-12 h-12 mx-auto mb-2" />
                <p class="text-sm font-semibold">QR Code indisponível</p>
              </div>
            </div>

            <div class="space-y-4">
              <div class="rounded-2xl border border-slate-100 p-4 bg-white">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Instância</p>
                <p class="text-sm text-slate-900 mt-1">
                  {{ authWhatsappStatus?.instance_name || 'Não configurada' }}
                </p>
                <p class="text-xs text-slate-500 mt-2">
                  Estado: <strong class="text-slate-700">{{ authWhatsappStatus?.state || '-' }}</strong>
                </p>
              </div>

              <div v-if="!isAuthWhatsappConfigured" class="rounded-2xl border border-amber-200 bg-amber-50 p-4">
                <p class="text-sm font-semibold text-amber-900">Configuração pendente no backend</p>
                <p class="text-xs text-amber-800 mt-1">
                  Defina <code>AUTH_WHATSAPP_INSTANCE_NAME</code> para habilitar essa conexão.
                </p>
              </div>

              <div v-if="authWhatsappPairingCode" class="rounded-2xl border border-indigo-100 bg-indigo-50 p-4">
                <p class="text-[11px] uppercase tracking-widest font-bold text-indigo-700">Pairing Code</p>
                <p class="mt-1 text-base font-black tracking-wider text-indigo-900">{{ authWhatsappPairingCode }}</p>
              </div>

              <div class="flex flex-wrap gap-2">
                <Button
                  v-if="isAuthWhatsappConfigured && !isAuthWhatsappConnected"
                  class="rounded-full"
                  :disabled="isAuthWhatsappBusy"
                  @click="connectAuthWhatsapp"
                >
                  <MessageSquare class="w-4 h-4 mr-2" />
                  {{ authWhatsappQrCode ? 'Gerar novo QR' : 'Conectar instância' }}
                </Button>
                <Button
                  v-if="isAuthWhatsappConfigured && isAuthWhatsappConnected"
                  variant="outline"
                  class="rounded-full border-red-200 text-red-700 hover:bg-red-50"
                  :disabled="isAuthWhatsappBusy"
                  @click="disconnectAuthWhatsapp"
                >
                  <LogOut class="w-4 h-4 mr-2" />
                  Desconectar
                </Button>
                <Button
                  variant="ghost"
                  class="rounded-full"
                  :disabled="isAuthWhatsappBusy"
                  @click="refreshAuthWhatsapp"
                >
                  <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': isAuthWhatsappBusy }" />
                  Atualizar status
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </section>

      <section class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card class="lg:col-span-2 rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-xl">Acessos de Psicólogos</CardTitle>
            <CardDescription>Ative contas, corrija onboarding e resolva problemas de acesso.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-4">
            <div class="flex flex-col md:flex-row gap-3 md:items-center md:justify-between">
              <div class="relative w-full md:max-w-sm">
                <Search class="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <Input v-model="search" class="pl-9 rounded-xl" placeholder="Buscar por nome, email ou id" />
              </div>
              <div class="flex items-center gap-2">
                <Button variant="ghost" class="rounded-full" :class="{ 'bg-slate-100': listFilter === 'all' }" @click="listFilter = 'all'">Todos</Button>
                <Button variant="ghost" class="rounded-full" :class="{ 'bg-amber-100 text-amber-800': listFilter === 'needs_support' }" @click="listFilter = 'needs_support'">Suporte</Button>
                <Button variant="ghost" class="rounded-full" :class="{ 'bg-emerald-100 text-emerald-800': listFilter === 'healthy' }" @click="listFilter = 'healthy'">Saudáveis</Button>
              </div>
            </div>

            <div class="border border-slate-100 rounded-2xl overflow-hidden">
              <div class="hidden lg:grid lg:grid-cols-[2fr_1fr_1fr_1fr_3fr] px-4 py-3 bg-slate-50 text-[11px] font-bold uppercase tracking-widest text-slate-500">
                <span>Psicólogo</span>
                <span>Onboarding</span>
                <span>Assinatura</span>
                <span>Atualizado</span>
                <span>Ações</span>
              </div>

              <div v-if="filteredPsychologists.length === 0" class="p-10 text-center text-slate-500 text-sm">
                Nenhum psicólogo encontrado com os filtros atuais.
              </div>

              <div v-for="person in filteredPsychologists" :key="person.id" class="grid grid-cols-1 lg:grid-cols-[2fr_1fr_1fr_1fr_3fr] gap-2 lg:gap-4 px-4 py-4 border-t border-slate-100 first:border-t-0 items-start lg:items-center">
                <div>
                  <p class="font-bold text-slate-900">{{ person.name }}</p>
                  <p class="text-xs text-slate-500">{{ person.email || person.id }}</p>
                </div>

                <div>
                  <Badge :variant="person.setup_completed ? 'default' : 'secondary'">
                    {{ person.setup_completed ? 'Concluído' : 'Pendente' }}
                  </Badge>
                </div>

                <div>
                  <Badge :variant="subscriptionBadgeVariant(person.subscription_status)">
                    {{ subscriptionStatusLabel(person.subscription_status) }}
                  </Badge>
                </div>

                <div class="text-xs text-slate-500">
                  {{ formatDate(person.updated_at) }}
                </div>

                <div class="space-y-2 w-full">
                  <div class="flex flex-wrap gap-2">
                    <Button
                      size="sm"
                      class="rounded-full"
                      title="Conclui o onboarding e ativa a assinatura da conta."
                      :disabled="isActionBusy(person.id, 'grant-access')"
                      @mouseenter="showTooltip('Conclui onboarding e ativa a assinatura desta conta.')"
                      @mouseleave="hideTooltip"
                      @click="grantAccess(person.id)"
                    >
                      <Sparkles class="w-3.5 h-3.5 mr-1" />
                      Liberar
                    </Button>

                    <Button
                      size="sm"
                      variant="outline"
                      class="rounded-full"
                      title="Marca o onboarding como concluído sem alterar outras preferências."
                      :disabled="isActionBusy(person.id, 'complete-onboarding') || person.setup_completed"
                      @mouseenter="showTooltip('Marca onboarding como concluído.')"
                      @mouseleave="hideTooltip"
                      @click="completeOnboarding(person.id)"
                    >
                      Onboarding
                    </Button>

                    <Button
                      size="sm"
                      variant="outline"
                      class="rounded-full"
                      title="Define o status da assinatura como ativa."
                      :disabled="isActionBusy(person.id, 'set-subscription') || normalizeSubscriptionStatus(person.subscription_status) === 'active'"
                      @mouseenter="showTooltip('Define a assinatura da conta como ativa.')"
                      @mouseleave="hideTooltip"
                      @click="activateSubscription(person.id)"
                    >
                      Ativar assinatura
                    </Button>

                    <Button
                      size="sm"
                      variant="ghost"
                      class="rounded-full"
                      title="Restaura as preferências de interface para o padrão."
                      :disabled="isActionBusy(person.id, 'reset-ui')"
                      @mouseenter="showTooltip('Reseta as preferências de interface do usuário.')"
                      @mouseleave="hideTooltip"
                      @click="resetUI(person.id)"
                    >
                      Reset UI
                    </Button>
                  </div>

                  <div class="flex flex-wrap items-center gap-2">
                    <Select
                      :model-value="getDraftSubscriptionStatus(person)"
                      @update:model-value="(value) => setDraftSubscriptionStatus(person.id, String(value))"
                    >
                      <SelectTrigger class="h-8 min-w-[160px] rounded-full bg-white">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem
                          v-for="status in subscriptionStatusOptions"
                          :key="status.value"
                          :value="status.value"
                        >
                          {{ status.label }}
                        </SelectItem>
                      </SelectContent>
                    </Select>

                    <Button
                      size="sm"
                      variant="outline"
                      class="rounded-full"
                      title="Aplica o novo status selecionado para a assinatura desta conta."
                      :disabled="
                        isActionBusy(person.id, 'set-subscription') ||
                        getDraftSubscriptionStatus(person) === normalizeSubscriptionStatus(person.subscription_status)
                      "
                      @mouseenter="showTooltip('Aplica o status selecionado da assinatura.')"
                      @mouseleave="hideTooltip"
                      @click="applyDraftSubscriptionStatus(person)"
                    >
                      Aplicar status
                    </Button>

                    <Button
                      size="sm"
                      variant="destructive"
                      class="rounded-full"
                      title="Remove permanentemente a conta e o acesso de login deste psicólogo."
                      :disabled="isActionBusy(person.id, 'delete-account')"
                      @mouseenter="showTooltip('Remove permanentemente a conta deste psicólogo.')"
                      @mouseleave="hideTooltip"
                      @click="deletePsychologistAccount(person)"
                    >
                      <Trash2 class="w-3.5 h-3.5 mr-1" />
                      Excluir conta
                    </Button>
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-3xl border-none shadow-sm h-fit">
          <CardHeader>
            <CardTitle class="text-xl">Fila de suporte</CardTitle>
            <CardDescription>Contas com maior chance de precisar de intervenção.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div v-if="supportQueue.length === 0" class="text-sm text-slate-500 py-2">
              Nenhuma conta pendente de suporte agora.
            </div>

            <div v-for="person in supportQueue" :key="person.id" class="p-4 rounded-2xl border border-slate-100 bg-slate-50/60">
              <div class="flex items-start justify-between gap-3">
                <div>
                  <p class="font-semibold text-slate-900 text-sm">{{ person.name }}</p>
                  <p class="text-xs text-slate-500 mt-0.5">{{ person.email || person.id }}</p>
                </div>
                <Badge variant="secondary">Suporte</Badge>
              </div>

              <div class="mt-3 flex items-center gap-2 text-xs text-slate-600">
                <Activity class="w-3.5 h-3.5" />
                setup: <strong>{{ person.setup_completed ? 'ok' : 'pendente' }}</strong>
                <span class="text-slate-300">•</span>
                assinatura: <strong>{{ subscriptionStatusLabel(person.subscription_status) }}</strong>
              </div>
            </div>
          </CardContent>
        </Card>
      </section>

      <section class="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <Card class="xl:col-span-2 rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-xl">Operação Contábil (Claims + Assignment)</CardTitle>
            <CardDescription>
              Defina o vínculo oficial contador-psicólogo por tenant ID e aplique claims automaticamente no Firebase.
            </CardDescription>
          </CardHeader>
          <CardContent class="space-y-5">
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div class="space-y-2">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Psicólogo</p>
                <Select v-model="selectedPsychologistId">
                  <SelectTrigger class="rounded-xl bg-white">
                    <SelectValue placeholder="Selecione um psicólogo" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem v-for="person in psychologists" :key="person.id" :value="person.id">
                      {{ person.name }} • {{ person.id }}
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div class="space-y-2">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Contador (cadastrado)</p>
                <Select v-model="selectedAccountantUid">
                  <SelectTrigger class="rounded-xl bg-white">
                    <SelectValue placeholder="Selecione um contador existente" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem v-for="accountant in availableAccountants" :key="accountant.uid" :value="accountant.uid">
                      {{ accountant.display_name || accountant.email || accountant.uid }}
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-[1fr_auto_auto] gap-3 items-end">
              <div class="space-y-2">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">E-mail do contador (manual)</p>
                <Input
                  v-model="manualAccountantEmail"
                  class="rounded-xl"
                  placeholder="contador@escritorio.com.br"
                />
              </div>

              <Button
                variant="outline"
                class="rounded-full"
                :disabled="isUpsertingAccountantClaims"
                @click="upsertAccountantClaims"
              >
                <MailPlus class="w-4 h-4 mr-2" />
                {{ isUpsertingAccountantClaims ? 'Aplicando...' : 'Aplicar claims' }}
              </Button>

              <Button
                class="rounded-full bg-slate-900 text-white"
                :disabled="isAssigningAccountant"
                @click="assignAccountant"
              >
                <UserCog class="w-4 h-4 mr-2" />
                {{ isAssigningAccountant ? 'Vinculando...' : 'Vincular contador' }}
              </Button>
            </div>

            <div class="rounded-2xl border border-slate-100 overflow-hidden">
              <div class="hidden md:grid md:grid-cols-[2fr_2fr_auto] px-4 py-3 bg-slate-50 text-[11px] font-bold uppercase tracking-widest text-slate-500">
                <span>Psicólogo (tenant)</span>
                <span>Contador vinculado</span>
                <span>Ações</span>
              </div>

              <div v-if="psychologists.length === 0" class="px-4 py-6 text-sm text-slate-500">
                Nenhum psicólogo cadastrado para vinculação.
              </div>

              <div
                v-for="person in psychologists"
                :key="person.id"
                class="grid grid-cols-1 md:grid-cols-[2fr_2fr_auto] items-center gap-2 px-4 py-3 border-t border-slate-100 first:border-t-0"
              >
                <div>
                  <p class="font-semibold text-slate-900">{{ person.name }}</p>
                  <p class="text-xs text-slate-500">{{ person.id }}</p>
                </div>

                <div>
                  <template v-if="assignmentByPsychologistId[person.id]">
                    <p class="font-medium text-slate-900">
                      {{ assignmentByPsychologistId[person.id]?.accountant_name || assignmentByPsychologistId[person.id]?.accountant_email || assignmentByPsychologistId[person.id]?.accountant_uid }}
                    </p>
                    <p class="text-xs text-slate-500">
                      {{ assignmentByPsychologistId[person.id]?.accountant_email || assignmentByPsychologistId[person.id]?.accountant_uid }}
                    </p>
                  </template>
                  <template v-else>
                    <p class="text-sm text-slate-400">Sem contador vinculado</p>
                  </template>
                </div>

                <div class="flex justify-start md:justify-end">
                  <Button
                    v-if="assignmentByPsychologistId[person.id]"
                    size="sm"
                    variant="destructive"
                    class="rounded-full"
                    :disabled="removingAssignmentForPsychologist === person.id"
                    @click="removeAssignment(person.id)"
                  >
                    <Link2 class="w-3.5 h-3.5 mr-1" />
                    Desvincular
                  </Button>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-3xl border-none shadow-sm h-fit">
          <CardHeader>
            <CardTitle class="text-xl">Leads de Contadores</CardTitle>
            <CardDescription>Propostas recebidas da landing pública de afiliação.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div v-if="accountantLeads.length === 0" class="text-sm text-slate-500 py-2">
              Nenhuma proposta recebida ainda.
            </div>

            <div v-for="lead in accountantLeads" :key="lead.id" class="p-4 rounded-2xl border border-slate-100 bg-slate-50/70">
              <div class="flex items-start justify-between gap-3">
                <div>
                  <p class="font-semibold text-slate-900 text-sm">{{ lead.name }}</p>
                  <p class="text-xs text-slate-500 mt-0.5">{{ lead.email }}</p>
                </div>
                <Badge variant="secondary">{{ lead.status || 'new' }}</Badge>
              </div>

              <div class="mt-3 space-y-1 text-xs text-slate-600">
                <p v-if="lead.office_name" class="flex items-center gap-1.5">
                  <Building2 class="w-3.5 h-3.5" />
                  {{ lead.office_name }}
                </p>
                <p v-if="typeof lead.price_per_psychologist === 'number'" class="flex items-center gap-1.5">
                  <CircleDollarSign class="w-3.5 h-3.5" />
                  {{ lead.price_per_psychologist.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' }) }} por psicólogo
                </p>
                <p v-if="lead.created_at" class="text-slate-500">
                  Recebido em {{ formatDate(lead.created_at) }}
                </p>
              </div>

              <div class="mt-3">
                <Button size="sm" variant="outline" class="rounded-full" @click="prefillAccountantLead(lead)">
                  Carregar no formulário
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </section>

      <section>
        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
              <div>
                <CardTitle class="text-xl">FAQ do Onboarding</CardTitle>
                <CardDescription>
                  Gerencie perguntas por etapa, aprove sugestões do chat e mantenha respostas padrão atualizadas.
                </CardDescription>
              </div>
              <div class="flex flex-wrap gap-2">
                <Button
                  variant="outline"
                  class="rounded-full"
                  :disabled="onboardingFaqRefreshing"
                  @click="toggleOnboardingFaqArchived"
                >
                  {{ onboardingFaqIncludeArchived ? 'Ocultar arquivadas' : 'Exibir arquivadas' }}
                </Button>
                <Button
                  variant="outline"
                  class="rounded-full"
                  :disabled="onboardingFaqRefreshing"
                  @click="refreshOnboardingFaq"
                >
                  <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': onboardingFaqRefreshing }" />
                  Atualizar FAQ
                </Button>
              </div>
            </div>
          </CardHeader>

          <CardContent class="space-y-6">
            <div class="grid grid-cols-1 md:grid-cols-5 gap-3">
              <button
                v-for="stepGroup in onboardingFaqSteps"
                :key="stepGroup.step"
                type="button"
                class="text-left rounded-2xl border p-3 transition-colors"
                :class="onboardingFaqSelectedStep === stepGroup.step ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-200 bg-white hover:border-slate-300'"
                @click="onboardingFaqSelectedStep = stepGroup.step"
              >
                <p class="text-[11px] uppercase tracking-widest font-bold opacity-80">Etapa {{ stepGroup.step }}</p>
                <p class="font-semibold text-sm mt-1">{{ stepGroup.title }}</p>
                <p class="text-xs mt-2 opacity-80">
                  {{ stepGroup.counts.active }} ativas •
                  {{ stepGroup.counts.draft }} drafts •
                  {{ stepGroup.counts.suggestion }} sugestões
                </p>
              </button>
            </div>

            <div class="rounded-2xl border border-slate-100 bg-slate-50/80 p-4">
              <p class="text-sm font-semibold text-slate-900">{{ onboardingFaqSelectedGroup.title }}</p>
              <p class="text-xs text-slate-600 mt-1">
                {{ onboardingFaqSelectedGroup.guidance || 'Sem orientação adicional cadastrada para esta etapa.' }}
              </p>
              <p class="text-xs text-slate-500 mt-2">
                Perguntas sem resposta automática no chat do onboarding entram aqui como <strong>suggestion</strong>.
              </p>
            </div>

            <div class="flex flex-wrap gap-2">
              <Button
                size="sm"
                variant="ghost"
                class="rounded-full"
                :class="{ 'bg-slate-100': onboardingFaqStatusFilter === 'all' }"
                @click="onboardingFaqStatusFilter = 'all'"
              >
                Todos
              </Button>
              <Button
                v-for="status in onboardingFaqStatusOptions"
                :key="status.value"
                size="sm"
                variant="ghost"
                class="rounded-full"
                :class="{ 'bg-slate-100': onboardingFaqStatusFilter === status.value }"
                @click="onboardingFaqStatusFilter = status.value"
              >
                {{ status.label }}
              </Button>
            </div>

            <div v-if="onboardingFaqLoading" class="py-8 flex justify-center">
              <Spinner class="w-6 h-6" />
            </div>

            <div v-else class="space-y-4">
              <div v-if="onboardingFaqFilteredItems.length === 0" class="rounded-2xl border border-dashed border-slate-200 p-6 text-sm text-slate-500">
                Nenhuma pergunta encontrada com o filtro atual nesta etapa.
              </div>

              <div
                v-for="item in onboardingFaqFilteredItems"
                :key="item.id"
                class="rounded-2xl border border-slate-100 bg-white p-4 space-y-3"
              >
                <div class="flex flex-wrap items-center justify-between gap-2">
                  <div class="flex items-center gap-2">
                    <Badge :variant="onboardingFaqStatusBadgeVariant(item.status)">
                      {{ onboardingFaqStatusLabel(item.status) }}
                    </Badge>
                    <span class="text-xs text-slate-500">ID: {{ item.id }}</span>
                  </div>
                  <div class="text-xs text-slate-500">
                    hits: <strong>{{ item.hit_count }}</strong>
                    <span v-if="item.last_seen_at">• última ocorrência {{ formatDate(item.last_seen_at) }}</span>
                  </div>
                </div>

                <div class="grid grid-cols-1 md:grid-cols-[2fr_1fr_1fr_120px] gap-3">
                  <Input v-model="item.question" class="rounded-xl" placeholder="Pergunta" />

                  <Select
                    :model-value="item.status"
                    @update:model-value="(value) => (item.status = normalizeOnboardingFaqStatus(String(value)))"
                  >
                    <SelectTrigger class="rounded-xl bg-white">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem v-for="status in onboardingFaqStatusOptions" :key="status.value" :value="status.value">
                        {{ status.label }}
                      </SelectItem>
                    </SelectContent>
                  </Select>

                  <Select
                    :model-value="String(item.step)"
                    @update:model-value="(value) => (item.step = Number(value) || 1)"
                  >
                    <SelectTrigger class="rounded-xl bg-white">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem v-for="step in onboardingFaqSteps" :key="step.step" :value="String(step.step)">
                        Etapa {{ step.step }} • {{ step.title }}
                      </SelectItem>
                    </SelectContent>
                  </Select>

                  <Input
                    :model-value="String(item.order)"
                    type="number"
                    min="0"
                    class="rounded-xl"
                    @update:model-value="(value) => (item.order = Number.parseInt(String(value), 10) || 0)"
                  />
                </div>

                <Input
                  v-model="item.aliases_text"
                  class="rounded-xl"
                  placeholder="Aliases (separados por vírgula ou quebra de linha)"
                />

                <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
                  <Input v-model="item.title" class="rounded-xl" placeholder="Título da etapa" />
                  <Input v-model="item.guidance" class="rounded-xl" placeholder="Orientação da etapa" />
                </div>

                <Textarea
                  v-model="item.answer"
                  class="min-h-24 rounded-2xl"
                  placeholder="Resposta da FAQ"
                />

                <div class="flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    class="rounded-full"
                    :disabled="onboardingFaqBusy(item.id)"
                    @click="saveOnboardingFaqItem(item)"
                  >
                    {{ onboardingFaqBusy(item.id) ? 'Salvando...' : 'Salvar' }}
                  </Button>

                  <Button
                    v-if="item.status === 'suggestion'"
                    size="sm"
                    variant="outline"
                    class="rounded-full"
                    :disabled="onboardingFaqBusy(item.id)"
                    @click="promoteOnboardingFaqSuggestion(item)"
                  >
                    Promover para ativa
                  </Button>

                  <Button
                    size="sm"
                    variant="outline"
                    class="rounded-full text-red-700 border-red-200 hover:bg-red-50"
                    :disabled="onboardingFaqBusy(item.id)"
                    @click="archiveOnboardingFaqItem(item)"
                  >
                    Arquivar
                  </Button>
                </div>
              </div>
            </div>

            <div class="grid grid-cols-1 xl:grid-cols-2 gap-6 pt-2">
              <Card class="rounded-2xl border border-slate-100 shadow-none">
                <CardHeader>
                  <CardTitle class="text-lg">Adicionar Pergunta</CardTitle>
                  <CardDescription>Crie um novo item FAQ para a etapa selecionada.</CardDescription>
                </CardHeader>
                <CardContent class="space-y-3">
                  <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
                    <Select
                      :model-value="String(onboardingFaqNew.step)"
                      @update:model-value="(value) => (onboardingFaqNew.step = Number(value) || onboardingFaqSelectedStep)"
                    >
                      <SelectTrigger class="rounded-xl bg-white">
                        <SelectValue placeholder="Etapa" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem v-for="step in onboardingFaqSteps" :key="step.step" :value="String(step.step)">
                          Etapa {{ step.step }} • {{ step.title }}
                        </SelectItem>
                      </SelectContent>
                    </Select>

                    <Select
                      :model-value="onboardingFaqNew.status"
                      @update:model-value="(value) => (onboardingFaqNew.status = normalizeOnboardingFaqStatus(String(value)))"
                    >
                      <SelectTrigger class="rounded-xl bg-white">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem
                          v-for="status in onboardingFaqStatusOptions.filter((item) => item.value !== 'archived')"
                          :key="status.value"
                          :value="status.value"
                        >
                          {{ status.label }}
                        </SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  <Input
                    v-model="onboardingFaqNew.question"
                    class="rounded-xl"
                    placeholder="Pergunta"
                  />

                  <Textarea
                    v-model="onboardingFaqNew.answer"
                    class="min-h-24 rounded-2xl"
                    placeholder="Resposta"
                  />

                  <Input
                    v-model="onboardingFaqNew.aliases_text"
                    class="rounded-xl"
                    placeholder="Aliases (opcional)"
                  />

                  <Input
                    v-model="onboardingFaqNew.source"
                    class="rounded-xl"
                    placeholder="source (ex.: manual, chat_unanswered, brainstorm_ai)"
                  />

                  <Button class="rounded-full" :disabled="onboardingFaqCreating" @click="createOnboardingFaqItem">
                    {{ onboardingFaqCreating ? 'Criando...' : 'Criar item' }}
                  </Button>
                </CardContent>
              </Card>

              <Card class="rounded-2xl border border-slate-100 shadow-none">
                <CardHeader>
                  <CardTitle class="text-lg">Brainstorm com IA</CardTitle>
                  <CardDescription>Gere sugestões e salve como draft para curadoria.</CardDescription>
                </CardHeader>
                <CardContent class="space-y-3">
                  <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
                    <Input
                      :model-value="String(onboardingFaqBrainstormCount)"
                      type="number"
                      min="1"
                      max="20"
                      class="rounded-xl"
                      @update:model-value="(value) => (onboardingFaqBrainstormCount = Math.min(20, Math.max(1, Number.parseInt(String(value), 10) || 5)))"
                    />

                    <Select v-model="onboardingFaqBrainstormModelId">
                      <SelectTrigger class="rounded-xl bg-white">
                        <SelectValue placeholder="Modelo" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem v-for="model in onboardingFaqModelOptions" :key="model.id" :value="model.id">
                          {{ model.label }}
                        </SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  <Textarea
                    v-model="onboardingFaqBrainstormGoal"
                    class="min-h-20 rounded-2xl"
                    placeholder="Objetivo do brainstorm (opcional)"
                  />

                  <Button class="rounded-full" :disabled="onboardingFaqBrainstormBusy" @click="runOnboardingFaqBrainstorm">
                    <Sparkles class="w-4 h-4 mr-2" />
                    {{ onboardingFaqBrainstormBusy ? 'Gerando...' : 'Gerar sugestões' }}
                  </Button>

                  <div v-if="onboardingFaqBrainstormSuggestions.length > 0" class="space-y-2 pt-2">
                    <div
                      v-for="(suggestion, index) in onboardingFaqBrainstormSuggestions"
                      :key="`${index}-${suggestion.question}`"
                      class="rounded-xl border border-slate-100 p-3 bg-slate-50/70"
                    >
                      <p class="text-sm font-semibold text-slate-900">{{ suggestion.question }}</p>
                      <p class="text-xs text-slate-600 mt-1">{{ suggestion.answer || 'Sem resposta sugerida.' }}</p>
                      <Button
                        size="sm"
                        variant="outline"
                        class="rounded-full mt-3"
                        :disabled="onboardingFaqBrainstormBusy"
                        @click="addBrainstormSuggestionAsDraft(suggestion, index)"
                      >
                        Adicionar como draft
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          </CardContent>
        </Card>
      </section>
    </template>
  </main>
</template>
