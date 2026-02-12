<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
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

const subscriptionBadgeVariant = (status: string) => {
  const normalized = normalizeSubscriptionStatus(status)
  if (normalized === 'active' || normalized === 'trialing') return 'default'
  if (normalized === 'past_due') return 'destructive'
  return 'secondary'
}

onMounted(() => {
  fetchData()
})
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
                  Último check: {{ systemHealth?.evolution_api?.last_check ? new Date(systemHealth.evolution_api.last_check.seconds * 1000).toLocaleString('pt-BR') : 'Nunca' }}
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
    </template>
  </main>
</template>
