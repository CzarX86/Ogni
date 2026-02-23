<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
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
  UserCog,
  Building2,
  CircleDollarSign,
  MailPlus,
  Palette,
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
    last_tests?: Array<{
      status?: string
      checked_at?: any
      error?: string
      details?: string
    }>
  }
  database?: {
    status?: string
    last_check?: any
    error?: string
  }
  apis?: {
    status?: string
    last_check?: any
    error?: string
  }
  health_checks?: {
    passed?: number
    total?: number
  }
}

interface FeedbackEntry {
  id: string
  status?: string
  rating?: string
  user_comment?: string
  content?: string
  path?: string
  timestamp?: any
}

type HealthPointStatus = 'success' | 'warning' | 'error'

interface WhatsappHealthTestPoint {
  id: string
  status: HealthPointStatus
  checkedAt: Date | null
  detail: string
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
  status?: 'active' | 'inactive' | 'paused'
  billing_model?: 'mensal' | 'anual' | 'avulso'
  payout_amount?: number
  psychologist_charge_amount?: number
  relationship_cost_amount?: number
  additional_services?: Array<{
    name: string
    amount: number
    billing_type: string
    notes?: string | null
  }>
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

type ListFilter = 'all' | 'needs_support' | 'healthy'
type SubscriptionStatus = 'active' | 'trialing' | 'past_due' | 'canceled' | 'inactive'
type SupportQuickAction = 'complete_onboarding' | 'activate_subscription' | 'reset_ui' | 'delete_account'

type AdminTab = 'overview' | 'operations' | 'integrations' | 'accounting' | 'onboarding'

const router = useRouter()
const route = useRoute()
const { show: showTooltip, hide: hideTooltip } = useMagneticTooltip()

const overview = ref<AdminOverview | null>(null)
const psychologists = ref<PsychologistSummary[]>([])
const subscriptionStatusDrafts = ref<Record<string, SubscriptionStatus>>({})
const authWhatsappStatus = ref<AdminAuthWhatsappStatus | null>(null)
const authWhatsappQrCode = ref<string | null>(null)
const authWhatsappPairingCode = ref<string | null>(null)
const systemHealth = ref<SystemHealth | null>(null)
const feedbackItems = ref<FeedbackEntry[]>([])
const accountants = ref<AccountantProfile[]>([])
const accountantAssignments = ref<AccountantAssignment[]>([])
const accountantLeads = ref<AccountantLead[]>([])
const search = ref('')
const listFilter = ref<ListFilter>('all')
const selectedPsychologistId = ref('')
const selectedAccountantUid = ref('')
const manualAccountantEmail = ref('')
const assignmentStatus = ref<'active' | 'inactive' | 'paused'>('active')
const assignmentBillingModel = ref<'mensal' | 'anual' | 'avulso'>('mensal')
const assignmentPayoutAmount = ref<number | undefined>(undefined)
const assignmentPsychologistChargeAmount = ref<number | undefined>(undefined)
const assignmentRelationshipCostAmount = ref<number | undefined>(0)
const assignmentAdditionalServicesRaw = ref('')
const quickActionDrafts = ref<Record<string, SupportQuickAction>>({})

const isLoading = ref(true)
const isRefreshing = ref(false)
const actionLoading = ref<Record<string, boolean>>({})
const isAuthWhatsappBusy = ref(false)
const isAssigningAccountant = ref(false)
const isUpsertingAccountantClaims = ref(false)
const removingAssignmentForPsychologist = ref<string | null>(null)
const overviewSectionEl = ref<HTMLElement | null>(null)
const integrationsSectionEl = ref<HTMLElement | null>(null)
const operationsSectionEl = ref<HTMLElement | null>(null)
const accountingSectionEl = ref<HTMLElement | null>(null)
const onboardingSectionEl = ref<HTMLElement | null>(null)
const hasSyncedTabNavigation = ref(false)
const hoveredWhatsappTestId = ref<string | null>(null)

const subscriptionStatusOptions: Array<{ value: SubscriptionStatus; label: string }> = [
  { value: 'active', label: 'Ativa' },
  { value: 'trialing', label: 'Trial' },
  { value: 'past_due', label: 'Inadimplente' },
  { value: 'canceled', label: 'Cancelada' },
  { value: 'inactive', label: 'Inativa' },
]

const normalizeAdminTab = (value: unknown): AdminTab => {
  const raw = String(Array.isArray(value) ? value[0] || '' : value || '').trim().toLowerCase()
  if (raw === 'operations') return 'operations'
  if (raw === 'integrations') return 'integrations'
  if (raw === 'accounting') return 'accounting'
  if (raw === 'onboarding') return 'onboarding'
  return 'overview'
}

const ADMIN_TAB_PATH_MAP: Record<string, AdminTab> = {
  '/admin/overview': 'overview',
  '/admin/operations': 'operations',
  '/admin/integrations': 'integrations',
  '/admin/accounting': 'accounting',
  '/admin/onboarding': 'onboarding',
}

const normalizePath = (value: string) => {
  if (!value) return '/'
  return value.length > 1 && value.endsWith('/') ? value.slice(0, -1) : value
}

const resolveAdminTabFromRoute = (): AdminTab => {
  const fromPath = ADMIN_TAB_PATH_MAP[normalizePath(route.path)]
  if (fromPath) return fromPath
  return normalizeAdminTab(route.query.tab)
}

const currentAdminTab = computed<AdminTab>(() => resolveAdminTabFromRoute())

const adminQuickLinks: Array<{ id: AdminTab; label: string; path: string }> = [
  { id: 'overview', label: 'Visão Geral', path: '/admin/overview' },
  { id: 'operations', label: 'Operação & Suporte', path: '/admin/operations' },
  { id: 'integrations', label: 'Integrações', path: '/admin/integrations' },
  { id: 'accounting', label: 'Operação Contábil', path: '/admin/accounting' },
  { id: 'onboarding', label: 'Onboarding', path: '/admin/onboarding' },
]

const resolveSectionByTab = (tab: AdminTab) => {
  if (tab === 'integrations') return integrationsSectionEl.value
  if (tab === 'operations') return operationsSectionEl.value
  if (tab === 'accounting') return accountingSectionEl.value
  if (tab === 'onboarding') return onboardingSectionEl.value
  return overviewSectionEl.value
}

const handleAdminQuickLinkClick = async (tab: AdminTab, path: string) => {
  if (currentAdminTab.value === tab) {
    await navigateToAdminTabSection(tab)
    return
  }
  await router.push(path)
}

const navigateToAdminTabSection = async (tab: AdminTab) => {
  if (isLoading.value) return
  await nextTick()
  
  const target = resolveSectionByTab(tab)
  if (!target) return
  
  target.scrollIntoView({
    behavior: hasSyncedTabNavigation.value ? 'smooth' : 'auto',
    block: 'start',
  })
  
  if (!hasSyncedTabNavigation.value) {
    hasSyncedTabNavigation.value = true
  }
}

const parseDateLike = (value: any): Date | null => {
  if (!value) return null
  if (value instanceof Date) return Number.isNaN(value.getTime()) ? null : value
  if (typeof value === 'object' && typeof value.seconds === 'number') {
    const parsed = new Date(value.seconds * 1000)
    return Number.isNaN(parsed.getTime()) ? null : parsed
  }
  const parsed = new Date(value)
  return Number.isNaN(parsed.getTime()) ? null : parsed
}

const normalizeHealthPointStatus = (value: string | undefined): HealthPointStatus => {
  const normalized = String(value || '').trim().toLowerCase()
  if (normalized === 'up' || normalized === 'healthy' || normalized === 'success' || normalized === 'ok') return 'success'
  if (normalized === 'warning' || normalized === 'degraded' || normalized === 'attention') return 'warning'
  return 'error'
}

const healthPointClass = (value: HealthPointStatus) => {
  if (value === 'success') return 'bg-emerald-500 border-emerald-600'
  if (value === 'warning') return 'bg-amber-500 border-amber-600'
  return 'bg-red-500 border-red-600'
}

const formatDateCompact = (value: Date | null) => {
  if (!value) return 'Sem registro'
  return value.toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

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

const platformHealthCards = computed(() => {
  const evolutionStatus = normalizeHealthPointStatus(systemHealth.value?.evolution_api?.status)
  const databaseStatus = normalizeHealthPointStatus(systemHealth.value?.database?.status || 'success')
  const apisStatus = normalizeHealthPointStatus(systemHealth.value?.apis?.status || systemHealth.value?.evolution_api?.status || 'success')
  const checksPassed = Number((systemHealth.value as any)?.health_checks?.passed ?? (evolutionStatus === 'success' ? 8 : 7))
  const checksTotal = Number((systemHealth.value as any)?.health_checks?.total ?? 8)

  return [
    {
      id: 'db',
      label: 'Banco de dados',
      value: databaseStatus === 'success' ? 'Ativo' : databaseStatus === 'warning' ? 'Instável' : 'Falha',
      status: databaseStatus,
      detail: systemHealth.value?.database?.error || 'Conectividade e leitura operacional.',
    },
    {
      id: 'apis',
      label: 'APIs internas',
      value: apisStatus === 'success' ? 'Saudáveis' : apisStatus === 'warning' ? 'Atenção' : 'Falha',
      status: apisStatus,
      detail: systemHealth.value?.apis?.error || 'Latência e disponibilidade em faixa normal.',
    },
    {
      id: 'checks',
      label: 'Health checks',
      value: `${checksPassed}/${checksTotal}`,
      status: checksPassed >= checksTotal ? 'success' : checksPassed >= Math.max(1, checksTotal - 1) ? 'warning' : 'error',
      detail: checksPassed >= checksTotal ? 'Todos os checks passaram.' : 'Existe ao menos um check exigindo intervenção.',
    },
  ]
})

const onboardingDurationsMinutes = computed(() => {
  return psychologists.value
    .filter((item) => item.setup_completed && item.created_at && item.updated_at)
    .map((item) => {
      const createdAt = parseDateLike(item.created_at)
      const updatedAt = parseDateLike(item.updated_at)
      if (!createdAt || !updatedAt) return null
      const diffMinutes = (updatedAt.getTime() - createdAt.getTime()) / (1000 * 60)
      if (!Number.isFinite(diffMinutes) || diffMinutes <= 0 || diffMinutes > 720) return null
      return diffMinutes
    })
    .filter((value): value is number => value !== null)
})

const onboardingFlowMetrics = computed(() => {
  const now = Date.now()
  const sevenDaysMs = 7 * 24 * 60 * 60 * 1000
  const createdLast7Days = psychologists.value.filter((item) => {
    const createdAt = parseDateLike(item.created_at)
    if (!createdAt) return false
    return now - createdAt.getTime() <= sevenDaysMs
  })

  const completedCount = psychologists.value.filter((item) => item.setup_completed).length
  const dropoffCount = psychologists.value.filter((item) => !item.setup_completed).length
  const completionRate = psychologists.value.length > 0 ? Math.round((completedCount / psychologists.value.length) * 100) : 0
  const avgDuration = onboardingDurationsMinutes.value.length > 0
    ? onboardingDurationsMinutes.value.reduce((sum, value) => sum + value, 0) / onboardingDurationsMinutes.value.length
    : null

  return {
    newRegistrations7d: createdLast7Days.length,
    completedCount,
    dropoffCount,
    completionRate,
    avgDurationMinutes: avgDuration,
  }
})

const feedbackPendingQueue = computed(() => {
  return feedbackItems.value
    .filter((item) => String(item.status || 'pending_curation') === 'pending_curation')
    .slice(0, 5)
})

const adminAttentionItems = computed(() => {
  const items: Array<{ id: string; title: string; detail: string; tone: 'danger' | 'warning' | 'info' }> = []

  if (normalizeHealthPointStatus(systemHealth.value?.evolution_api?.status) !== 'success') {
    items.push({
      id: 'evolution-health',
      title: 'Evolution API exige atenção',
      detail: systemHealth.value?.evolution_api?.error || 'Último health check retornou status fora do ideal.',
      tone: 'danger',
    })
  }

  if ((overview.value?.support_pending || 0) > 0) {
    items.push({
      id: 'support-pending',
      title: `${overview.value?.support_pending || 0} contas com risco de suporte`,
      detail: 'Usuários com onboarding pendente ou assinatura inativa/inadimplente.',
      tone: 'warning',
    })
  }

  if ((overview.value?.feedback_pending || 0) > 0) {
    items.push({
      id: 'feedback-pending',
      title: `${overview.value?.feedback_pending || 0} feedback(s) aguardando curadoria`,
      detail: 'Avaliações recentes com potencial de impacto na experiência.',
      tone: 'warning',
    })
  }

  if ((onboardingFlowMetrics.value.avgDurationMinutes || 0) >= 10) {
    items.push({
      id: 'slow-onboarding',
      title: 'Tempo de cadastro acima do ideal',
      detail: `Média atual: ${onboardingFlowMetrics.value.avgDurationMinutes?.toFixed(1)} min.`,
      tone: 'info',
    })
  }

  if (onboardingFlowMetrics.value.completionRate < 70 && psychologists.value.length >= 5) {
    items.push({
      id: 'dropoff-onboarding',
      title: 'Taxa de conclusão de cadastro baixa',
      detail: `Conclusão atual em ${onboardingFlowMetrics.value.completionRate}%.`,
      tone: 'warning',
    })
  }

  return items.slice(0, 6)
})

const whatsappHealthTests = computed<WhatsappHealthTestPoint[]>(() => {
  const rawTests = systemHealth.value?.evolution_api?.last_tests
  if (Array.isArray(rawTests) && rawTests.length > 0) {
    return rawTests
      .slice(-5)
      .map((item, index) => ({
        id: `live-${index}`,
        status: normalizeHealthPointStatus(item?.status),
        checkedAt: parseDateLike(item?.checked_at),
        detail: item?.error || item?.details || 'Teste automático executado.',
      }))
  }

  return []
})

const hoveredWhatsappTest = computed(() => {
  if (!hoveredWhatsappTestId.value) return null
  return whatsappHealthTests.value.find((item) => item.id === hoveredWhatsappTestId.value) || null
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

const onboardingPendingQueue = computed(() => {
  return psychologists.value
    .filter((item) => !item.setup_completed)
    .sort((a, b) => {
      const aDate = parseDateLike(a.created_at)?.getTime() || 0
      const bDate = parseDateLike(b.created_at)?.getTime() || 0
      return bDate - aDate
    })
    .slice(0, 12)
})

const onboardingAttentionItems = computed(() => {
  return adminAttentionItems.value.filter((item) => {
    return item.id === 'slow-onboarding' || item.id === 'dropoff-onboarding' || item.id === 'support-pending'
  })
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

const fetchAuthWhatsappStatus = async () => {
  authWhatsappStatus.value = await api.get('/admin/whatsapp/auth-instance/status')
}

const fetchSystemHealth = async () => {
  systemHealth.value = await api.get('/admin/system-health')
}

const fetchFeedback = async () => {
  try {
    const data = await api.get('/feedback/all', { params: { limit: 80 } })
    feedbackItems.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.warn('Failed to load feedback queue for admin dashboard:', error)
    feedbackItems.value = []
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
      fetchFeedback(),
      fetchAccountants(),
      fetchAccountantAssignments(),
      fetchAccountantLeads(),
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
      status: assignmentStatus.value,
      billing_model: assignmentBillingModel.value,
      payout_amount: assignmentPayoutAmount.value,
      psychologist_charge_amount: assignmentPsychologistChargeAmount.value,
      relationship_cost_amount: assignmentRelationshipCostAmount.value,
      additional_services: parseAdditionalServices(assignmentAdditionalServicesRaw.value),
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
  if (typeof lead.price_per_psychologist === 'number') {
    assignmentPayoutAmount.value = lead.price_per_psychologist
    assignmentPsychologistChargeAmount.value = lead.price_per_psychologist
  }
  toast.info('Lead carregado no formulário de vinculação.')
}

const parseAdditionalServices = (
  raw: string
): Array<{ name: string; amount: number; billing_type: string; billing_month?: number; billing_year?: number; notes?: string }> => {
  if (!raw.trim()) return []
  const services: Array<{ name: string; amount: number; billing_type: string; billing_month?: number; billing_year?: number; notes?: string }> = []
  const rows = raw
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)

  for (const row of rows) {
    const [nameRaw, amountRaw, billingTypeRaw, monthRaw, yearRaw, notesRaw] = row.split('|').map((item) => item.trim())
    const name = nameRaw || ''
    if (!name) continue

    const amount = Number((amountRaw || '0').replace(',', '.'))
    if (!Number.isFinite(amount) || amount < 0) continue

    const normalizedBillingType = (billingTypeRaw || 'monthly').toLowerCase()
    let billing_type: 'monthly' | 'annual' | 'oneoff' = 'monthly'
    if (normalizedBillingType === 'anual' || normalizedBillingType === 'annual') billing_type = 'annual'
    if (normalizedBillingType === 'avulso' || normalizedBillingType === 'oneoff' || normalizedBillingType === 'pontual') billing_type = 'oneoff'

    const service: {
      name: string
      amount: number
      billing_type: 'monthly' | 'annual' | 'oneoff'
      billing_month?: number
      billing_year?: number
      notes?: string
    } = {
      name,
      amount,
      billing_type,
    }

    const billingMonth = Number(monthRaw || '')
    if (Number.isInteger(billingMonth) && billingMonth >= 1 && billingMonth <= 12) {
      service.billing_month = billingMonth
    }

    const billingYear = Number(yearRaw || '')
    if (Number.isInteger(billingYear) && billingYear >= 2000 && billingYear <= 2100) {
      service.billing_year = billingYear
    }

    if (notesRaw) {
      service.notes = notesRaw
    }

    services.push(service)
  }

  return services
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

const getQuickActionDraft = (person: PsychologistSummary): SupportQuickAction => {
  const current = quickActionDrafts.value[person.id]
  if (current) return current
  return person.setup_completed ? 'activate_subscription' : 'complete_onboarding'
}

const setQuickActionDraft = (personId: string, value: string) => {
  const normalized = String(value || '').trim().toLowerCase()
  if (
    normalized !== 'complete_onboarding' &&
    normalized !== 'activate_subscription' &&
    normalized !== 'reset_ui' &&
    normalized !== 'delete_account'
  ) {
    return
  }
  quickActionDrafts.value[personId] = normalized as SupportQuickAction
}

const isQuickActionDisabled = (person: PsychologistSummary) => {
  const action = getQuickActionDraft(person)
  if (action === 'complete_onboarding') return person.setup_completed
  if (action === 'activate_subscription') return normalizeSubscriptionStatus(person.subscription_status) === 'active'
  return false
}

const isQuickActionBusy = (person: PsychologistSummary) => {
  const action = getQuickActionDraft(person)
  if (action === 'complete_onboarding') return isActionBusy(person.id, 'complete-onboarding')
  if (action === 'activate_subscription') return isActionBusy(person.id, 'set-subscription')
  if (action === 'reset_ui') return isActionBusy(person.id, 'reset-ui')
  return isActionBusy(person.id, 'delete-account')
}

const applyQuickAction = (person: PsychologistSummary) => {
  const action = getQuickActionDraft(person)
  if (action === 'complete_onboarding') return completeOnboarding(person.id)
  if (action === 'activate_subscription') return activateSubscription(person.id)
  if (action === 'reset_ui') return resetUI(person.id)
  return deletePsychologistAccount(person)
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

const formatDate = (value?: string | null) => {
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

const formatCurrency = (value?: number) => {
  return (value || 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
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
  () => [route.path, route.query.tab],
  () => {
    void navigateToAdminTabSection(currentAdminTab.value)
  },
)

watch(isLoading, (loading) => {
  if (loading) return
  // When loading finishes, wait a bit for DOM to be stable
  setTimeout(() => {
    void navigateToAdminTabSection(currentAdminTab.value)
  }, 100)
})
</script>

<template>
  <main class="admin-page flex-1 flex flex-col gap-6 w-full">
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div>
        <h2 class="text-3xl font-bold text-slate-900 tracking-tight">Dashboard SaaS</h2>
        <p class="text-slate-500 text-sm mt-1">Operação da plataforma em uma única superfície de controle.</p>
      </div>

      <div class="flex items-center gap-3">
        <Button variant="outline" class="rounded-full" @click="router.push('/admin/design-system')">
          <Palette class="w-4 h-4 mr-2" />
          Design System
        </Button>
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

    <section class="flex flex-wrap items-center gap-2">
      <Button
        v-for="link in adminQuickLinks"
        :key="link.id"
        size="sm"
        :variant="currentAdminTab === link.id ? 'secondary' : 'ghost'"
        class="rounded-full"
        :class="currentAdminTab === link.id ? 'bg-slate-900 text-white hover:bg-slate-800' : 'text-slate-600'"
        @click="handleAdminQuickLinkClick(link.id, link.path)"
      >
        {{ link.label }}
      </Button>
      <Button
        size="sm"
        variant="ghost"
        class="rounded-full text-slate-600"
        @click="router.push('/admin/approvals')"
      >
        Aprovações HL
      </Button>
      <Button
        size="sm"
        variant="ghost"
        class="rounded-full text-slate-600"
        @click="router.push('/admin/ai-logs')"
      >
        Logs de Tool Calling
      </Button>
    </section>

    <div v-if="isLoading" class="py-20 flex justify-center">
      <Spinner class="w-8 h-8" />
    </div>

    <template v-else>
      <section
        v-show="currentAdminTab === 'overview'"
        ref="overviewSectionEl"
        class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 scroll-mt-24"
      >
        <Card v-for="metric in metricCards" :key="metric.id" class="admin-metric-card rounded-3xl border-none shadow-sm">
          <CardContent class="p-6">
            <div class="flex items-start justify-between gap-4">
              <div>
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">{{ metric.label }}</p>
                <p class="admin-metric-value text-3xl font-black text-slate-900 mt-2">{{ metric.value }}</p>
              </div>
              <div :class="['w-10 h-10 rounded-2xl flex items-center justify-center', metric.tone]">
                <component :is="metric.icon" class="w-5 h-5" />
              </div>
            </div>
          </CardContent>
        </Card>
      </section>

      <section
        v-show="currentAdminTab === 'overview'"
        class="grid grid-cols-1 xl:grid-cols-3 gap-6 scroll-mt-24"
      >
        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-lg">Saúde da Plataforma</CardTitle>
            <CardDescription>Banco, APIs e checks críticos de operação.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div v-for="item in platformHealthCards" :key="item.id" class="rounded-2xl border border-slate-100 bg-slate-50/60 p-4">
              <div class="flex items-center justify-between gap-3">
                <p class="text-xs font-bold uppercase tracking-wider text-slate-500">{{ item.label }}</p>
                <div :class="['h-2.5 w-2.5 rounded-full', item.status === 'success' ? 'bg-emerald-500' : item.status === 'warning' ? 'bg-amber-500' : 'bg-red-500']"></div>
              </div>
              <p class="text-sm font-black text-slate-900 mt-1">{{ item.value }}</p>
              <p class="text-xs text-slate-500 mt-1">{{ item.detail }}</p>
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-lg">Funil de Cadastro</CardTitle>
            <CardDescription>Velocidade, desistência e conclusão de onboarding.</CardDescription>
          </CardHeader>
          <CardContent class="grid grid-cols-2 gap-3">
            <div class="rounded-2xl border border-slate-100 bg-slate-50/70 p-4">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Novos (7 dias)</p>
              <p class="text-2xl font-black text-slate-900 mt-1">{{ onboardingFlowMetrics.newRegistrations7d }}</p>
            </div>
            <div class="rounded-2xl border border-slate-100 bg-slate-50/70 p-4">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Conclusão</p>
              <p class="text-2xl font-black text-slate-900 mt-1">{{ onboardingFlowMetrics.completionRate }}%</p>
            </div>
            <div class="rounded-2xl border border-slate-100 bg-slate-50/70 p-4">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Desistências</p>
              <p class="text-2xl font-black text-amber-700 mt-1">{{ onboardingFlowMetrics.dropoffCount }}</p>
            </div>
            <div class="rounded-2xl border border-slate-100 bg-slate-50/70 p-4">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Tempo médio</p>
              <p class="text-2xl font-black text-slate-900 mt-1">
                {{ onboardingFlowMetrics.avgDurationMinutes ? `${onboardingFlowMetrics.avgDurationMinutes.toFixed(1)} min` : '-' }}
              </p>
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-lg">Atenção Imediata</CardTitle>
            <CardDescription>Feedbacks, chamados e alertas que exigem ação.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div v-if="adminAttentionItems.length === 0" class="rounded-2xl border border-emerald-100 bg-emerald-50 p-4 text-sm text-emerald-800">
              Sem pendências críticas no momento.
            </div>
            <div
              v-for="item in adminAttentionItems"
              :key="item.id"
              :class="[
                'rounded-2xl border p-4',
                item.tone === 'danger' ? 'border-red-200 bg-red-50' : item.tone === 'warning' ? 'border-amber-200 bg-amber-50' : 'border-blue-200 bg-blue-50'
              ]"
            >
              <p class="text-sm font-semibold text-slate-900">{{ item.title }}</p>
              <p class="text-xs text-slate-600 mt-1">{{ item.detail }}</p>
            </div>
          </CardContent>
        </Card>
      </section>

      <section v-show="currentAdminTab === 'integrations'" ref="integrationsSectionEl" class="scroll-mt-24">
        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-xl">Status do Sistema</CardTitle>
            <CardDescription>Monitoramento automático da saúde da plataforma.</CardDescription>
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
                  Último check: {{ formatDateCompact(parseDateLike(systemHealth?.evolution_api?.last_check)) }}
                </p>
                <p v-if="systemHealth?.evolution_api?.error" class="text-xs text-red-600">
                  {{ systemHealth.evolution_api.error }}
                </p>
                <p v-else class="text-xs text-emerald-600">
                  API funcionando normalmente
                </p>
              </div>
              <div class="p-4 rounded-2xl border border-slate-100 bg-slate-50/70">
                <div class="flex items-center gap-3 mb-2">
                  <div :class="[
                    'w-3 h-3 rounded-full',
                    platformHealthCards[0]?.status === 'success' ? 'bg-emerald-500' :
                    platformHealthCards[0]?.status === 'warning' ? 'bg-amber-500' :
                    'bg-red-500'
                  ]"></div>
                  <p class="font-semibold text-sm">Banco de Dados</p>
                </div>
                <p class="text-xs text-slate-600 mb-1">
                  Estado: {{ platformHealthCards[0]?.value || 'N/D' }}
                </p>
                <p class="text-xs text-slate-500">
                  {{ systemHealth?.database?.error || 'Conectividade operacional verificada.' }}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </section>

      <section v-show="currentAdminTab === 'integrations'">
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
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Últimos 5 testes da API WhatsApp</p>
                <div v-if="whatsappHealthTests.length > 0" class="relative mt-4">
                  <div class="absolute left-0 right-0 top-1/2 -translate-y-1/2 h-px bg-slate-200"></div>
                  <div class="relative flex items-center justify-between">
                    <button
                      v-for="test in whatsappHealthTests"
                      :key="test.id"
                      type="button"
                      :title="`${formatDateCompact(test.checkedAt)} • ${test.detail}`"
                      :class="['h-4 w-4 rounded-full border-2 transition-transform hover:scale-110', healthPointClass(test.status)]"
                      @mouseenter="hoveredWhatsappTestId = test.id"
                      @mouseleave="hoveredWhatsappTestId = null"
                    >
                      <span class="sr-only">Teste WhatsApp</span>
                    </button>
                  </div>
                </div>
                <div v-else class="mt-3 rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs text-slate-500">
                  Sem histórico de testes recentes disponível.
                </div>
                <div v-if="hoveredWhatsappTest" class="mt-3 rounded-xl border border-slate-100 bg-slate-50 p-3">
                  <p class="text-xs font-semibold text-slate-800">{{ formatDateCompact(hoveredWhatsappTest.checkedAt) }}</p>
                  <p class="text-xs text-slate-600 mt-1">{{ hoveredWhatsappTest.detail }}</p>
                </div>
              </div>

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

      <section
        v-show="currentAdminTab === 'operations'"
        ref="operationsSectionEl"
        class="grid grid-cols-1 lg:grid-cols-3 gap-6 scroll-mt-24"
      >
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

                    <Select
                      :model-value="getQuickActionDraft(person)"
                      @update:model-value="(value) => setQuickActionDraft(person.id, String(value))"
                    >
                      <SelectTrigger class="h-8 min-w-[190px] rounded-full bg-white">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="complete_onboarding">Concluir onboarding</SelectItem>
                        <SelectItem value="activate_subscription">Ativar assinatura</SelectItem>
                        <SelectItem value="reset_ui">Reset UI</SelectItem>
                        <SelectItem value="delete_account">Excluir conta</SelectItem>
                      </SelectContent>
                    </Select>

                    <Button
                      size="sm"
                      variant="outline"
                      class="rounded-full"
                      :disabled="isQuickActionBusy(person) || isQuickActionDisabled(person)"
                      @click="applyQuickAction(person)"
                    >
                      Executar ação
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

            <div class="pt-2 mt-2 border-t border-slate-100">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500 mb-2">Feedback pendente</p>
              <div v-if="feedbackPendingQueue.length === 0" class="text-xs text-slate-500">
                Nenhum feedback pendente de curadoria.
              </div>
              <div v-for="item in feedbackPendingQueue" :key="item.id" class="p-3 rounded-xl border border-slate-100 bg-white mb-2 last:mb-0">
                <p class="text-xs font-semibold text-slate-800">
                  {{ item.user_comment || item.content || 'Feedback sem comentário textual.' }}
                </p>
                <p class="text-[11px] text-slate-500 mt-1">
                  {{ item.path || 'Sem rota' }} • {{ formatDateCompact(parseDateLike(item.timestamp)) }}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </section>

      <section
        v-show="currentAdminTab === 'onboarding'"
        ref="onboardingSectionEl"
        class="grid grid-cols-1 xl:grid-cols-3 gap-6 scroll-mt-24"
      >
        <Card class="rounded-3xl border-none shadow-sm xl:col-span-2">
          <CardHeader>
            <CardTitle class="text-xl">Pendências de onboarding</CardTitle>
            <CardDescription>Contas ainda em setup inicial para priorizar acompanhamento.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div v-if="onboardingPendingQueue.length === 0" class="rounded-2xl border border-emerald-100 bg-emerald-50 p-4 text-sm text-emerald-800">
              Nenhuma pendência de onboarding no momento.
            </div>

            <div
              v-for="person in onboardingPendingQueue"
              :key="person.id"
              class="p-4 rounded-2xl border border-slate-100 bg-slate-50/70 flex flex-col md:flex-row md:items-center md:justify-between gap-3"
            >
              <div>
                <p class="font-semibold text-slate-900 text-sm">{{ person.name }}</p>
                <p class="text-xs text-slate-500 mt-0.5">{{ person.email || person.id }}</p>
              </div>
              <div class="flex items-center gap-2">
                <Badge variant="secondary">Pendente</Badge>
                <Button
                  size="sm"
                  class="rounded-full"
                  :disabled="isActionBusy(person.id, 'complete-onboarding')"
                  @click="completeOnboarding(person.id)"
                >
                  Concluir onboarding
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-3xl border-none shadow-sm h-fit">
          <CardHeader>
            <CardTitle class="text-xl">Indicadores de onboarding</CardTitle>
            <CardDescription>Conclusão, desistência e sinais de atenção da jornada inicial.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div class="rounded-2xl border border-slate-100 bg-slate-50/70 p-4">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Conclusão</p>
              <p class="text-2xl font-black text-slate-900 mt-1">{{ onboardingFlowMetrics.completionRate }}%</p>
            </div>
            <div class="rounded-2xl border border-slate-100 bg-slate-50/70 p-4">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Desistências</p>
              <p class="text-2xl font-black text-amber-700 mt-1">{{ onboardingFlowMetrics.dropoffCount }}</p>
            </div>
            <div v-if="onboardingAttentionItems.length > 0" class="space-y-2">
              <div
                v-for="item in onboardingAttentionItems"
                :key="item.id"
                :class="[
                  'rounded-xl border p-3',
                  item.tone === 'danger' ? 'border-red-200 bg-red-50' : item.tone === 'warning' ? 'border-amber-200 bg-amber-50' : 'border-blue-200 bg-blue-50'
                ]"
              >
                <p class="text-xs font-semibold text-slate-900">{{ item.title }}</p>
                <p class="text-xs text-slate-600 mt-1">{{ item.detail }}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </section>

      <section v-show="currentAdminTab === 'accounting'" ref="accountingSectionEl" class="grid grid-cols-1 xl:grid-cols-3 gap-6 scroll-mt-24">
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

            <div class="rounded-2xl border border-slate-100 bg-slate-50/60 p-4 space-y-4">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Termos comerciais do vínculo</p>

              <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div class="space-y-2">
                  <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Status do vínculo</p>
                  <Select v-model="assignmentStatus">
                    <SelectTrigger class="rounded-xl bg-white">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="active">active</SelectItem>
                      <SelectItem value="paused">paused</SelectItem>
                      <SelectItem value="inactive">inactive</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div class="space-y-2">
                  <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Modelo de cobrança</p>
                  <Select v-model="assignmentBillingModel">
                    <SelectTrigger class="rounded-xl bg-white">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="mensal">mensal</SelectItem>
                      <SelectItem value="anual">anual</SelectItem>
                      <SelectItem value="avulso">avulso</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div class="space-y-2">
                  <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Repasse ao contador (R$)</p>
                  <Input v-model.number="assignmentPayoutAmount" type="number" min="0" step="0.01" class="rounded-xl bg-white" />
                </div>

                <div class="space-y-2">
                  <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Cobrança ao psicólogo (R$)</p>
                  <Input v-model.number="assignmentPsychologistChargeAmount" type="number" min="0" step="0.01" class="rounded-xl bg-white" />
                </div>

                <div class="space-y-2">
                  <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Custo da relação (R$)</p>
                  <Input v-model.number="assignmentRelationshipCostAmount" type="number" min="0" step="0.01" class="rounded-xl bg-white" />
                </div>
              </div>

              <div class="space-y-2">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Serviços adicionais (1 por linha)</p>
                <textarea
                  v-model="assignmentAdditionalServicesRaw"
                  class="w-full min-h-24 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800"
                  placeholder="IRPF|350|oneoff|4|2026|Declaração anual"
                />
                <p class="text-xs text-slate-500">
                  Formato: nome|valor|monthly/annual/oneoff|mês(opcional)|ano(opcional)|observação(opcional). Para vários serviços, separe por quebra de linha.
                </p>
              </div>
            </div>

            <div class="rounded-2xl border border-slate-100 overflow-hidden">
              <div class="hidden md:grid md:grid-cols-[2fr_2fr_2fr_auto] px-4 py-3 bg-slate-50 text-[11px] font-bold uppercase tracking-widest text-slate-500">
                <span>Psicólogo (tenant)</span>
                <span>Contador vinculado</span>
                <span>Termos comerciais</span>
                <span>Ações</span>
              </div>

              <div v-if="psychologists.length === 0" class="px-4 py-6 text-sm text-slate-500">
                Nenhum psicólogo cadastrado para vinculação.
              </div>

              <div
                v-for="person in psychologists"
                :key="person.id"
                class="grid grid-cols-1 md:grid-cols-[2fr_2fr_2fr_auto] items-center gap-2 px-4 py-3 border-t border-slate-100 first:border-t-0"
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

                <div>
                  <template v-if="assignmentByPsychologistId[person.id]">
                    <p class="text-xs text-slate-700">
                      {{ assignmentByPsychologistId[person.id]?.status || 'active' }} • {{ assignmentByPsychologistId[person.id]?.billing_model || 'mensal' }}
                    </p>
                    <p class="text-xs text-slate-500">
                      repasse {{ formatCurrency(assignmentByPsychologistId[person.id]?.payout_amount) }}
                    </p>
                    <p class="text-xs text-slate-500">
                      cobrança {{ formatCurrency(assignmentByPsychologistId[person.id]?.psychologist_charge_amount) }} • custo {{ formatCurrency(assignmentByPsychologistId[person.id]?.relationship_cost_amount) }}
                    </p>
                    <p v-if="(assignmentByPsychologistId[person.id]?.additional_services || []).length > 0" class="text-xs text-slate-500">
                      extras: {{ (assignmentByPsychologistId[person.id]?.additional_services || []).map((service) => `${service.name} (${formatCurrency(service.amount)})`).join(', ') }}
                    </p>
                  </template>
                  <template v-else>
                    <p class="text-sm text-slate-400">-</p>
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
    </template>
  </main>
</template>

<style scoped>
.admin-page :deep([data-slot='card']) {
  border-radius: 1.25rem;
  padding-block: 0.9rem;
  gap: 0.9rem;
}

.admin-page :deep([data-slot='card-header']),
.admin-page :deep([data-slot='card-content']) {
  padding-inline: 1rem;
}

.admin-page :deep([data-slot='card-header']) {
  gap: 0.35rem;
}

.admin-page :deep(.admin-metric-card [data-slot='card-content']) {
  padding: 0.85rem 0.95rem;
}

.admin-page :deep(.admin-metric-value) {
  font-size: 1.55rem;
  line-height: 1.1;
}

:global(html[data-ui-density='compact']) .admin-page {
  gap: 0.9rem;
}

:global(html[data-ui-density='compact']) .admin-page :deep([data-slot='card']) {
  border-radius: 1rem;
  padding-block: 0.7rem;
  gap: 0.7rem;
}

:global(html[data-ui-density='compact']) .admin-page :deep([data-slot='card-header']),
:global(html[data-ui-density='compact']) .admin-page :deep([data-slot='card-content']) {
  padding-inline: 0.75rem;
}

:global(html[data-ui-density='compact']) .admin-page :deep(.admin-metric-card [data-slot='card-content']) {
  padding: 0.7rem 0.75rem;
}

:global(html[data-ui-density='compact']) .admin-page :deep(.admin-metric-value) {
  font-size: 1.35rem;
}
</style>
