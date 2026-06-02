<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Badge from '@/components/ui/badge'
import { Spinner } from '@/components/ui/spinner'
import { Activity, RefreshCcw, Search, Trash2 } from 'lucide-vue-next'

interface PsychologistSummary {
  id: string
  name: string
  email: string
  setup_completed: boolean
  subscription_status: string
  updated_at?: string | null
  created_at?: string | null
  requires_support: boolean
}

interface FeedbackEntry {
  id: string
  status?: string
  user_comment?: string
  content?: string
  path?: string
  timestamp?: any
}

type ListFilter = 'all' | 'needs_support' | 'healthy'
type SubscriptionStatus = 'active' | 'trialing' | 'past_due' | 'canceled' | 'inactive'

const route = useRoute()
const isLoading = ref(true)
const isRefreshing = ref(false)
const actionLoading = ref<Record<string, boolean>>({})
const psychologists = ref<PsychologistSummary[]>([])
const feedbackItems = ref<FeedbackEntry[]>([])
const search = ref('')
const listFilter = ref<ListFilter>('all')
const subscriptionStatusDrafts = ref<Record<string, SubscriptionStatus>>({})

const subscriptionStatusOptions: Array<{ value: SubscriptionStatus; label: string }> = [
  { value: 'active', label: 'Ativa' },
  { value: 'trialing', label: 'Trial' },
  { value: 'past_due', label: 'Inadimplente' },
  { value: 'canceled', label: 'Cancelada' },
  { value: 'inactive', label: 'Inativa' },
]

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

const subscriptionBadgeVariant = (status: string) => {
  const normalized = normalizeSubscriptionStatus(status)
  if (normalized === 'active' || normalized === 'trialing') return 'default'
  if (normalized === 'past_due') return 'destructive'
  return 'secondary'
}

const parseDateLike = (value: any): Date | null => {
  if (!value) return null
  const parsed = new Date(value)
  if (Number.isNaN(parsed.getTime())) return null
  return parsed
}

const formatDate = (value?: string | null) => {
  if (!value) return '-'
  const parsed = new Date(value)
  if (Number.isNaN(parsed.getTime())) return '-'
  return parsed.toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

const fetchPsychologists = async () => {
  const data = await api.get('/admin/psychologists', { params: { limit: 250 } })
  psychologists.value = Array.isArray(data) ? data : []
  subscriptionStatusDrafts.value = Object.fromEntries(
    psychologists.value.map((person) => [person.id, normalizeSubscriptionStatus(person.subscription_status)]),
  ) as Record<string, SubscriptionStatus>
}

const fetchFeedback = async () => {
  try {
    const data = await api.get('/feedback/all', { params: { limit: 40 } })
    feedbackItems.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.warn('Failed to load feedback queue:', error)
    feedbackItems.value = []
  }
}

const fetchData = async (refresh = false) => {
  try {
    if (refresh) isRefreshing.value = true
    else isLoading.value = true
    await Promise.all([fetchPsychologists(), fetchFeedback()])
  } catch (error: any) {
    console.error('Failed to load admin operations:', error)
    toast.error(error?.message || 'Falha ao carregar operacao e suporte.')
  } finally {
    isLoading.value = false
    isRefreshing.value = false
  }
}

const actionKey = (id: string, action: string) => `${id}:${action}`
const isActionBusy = (id: string, action: string) => actionLoading.value[actionKey(id, action)] === true

const runSupportAction = async (id: string, action: string, request: () => Promise<any>, successMessage: string) => {
  const key = actionKey(id, action)
  try {
    actionLoading.value[key] = true
    await request()
    toast.success(successMessage)
    await fetchData(true)
  } catch (error: any) {
    console.error(`Failed to run support action (${action}):`, error)
    toast.error(error?.message || 'Falha ao executar acao de suporte.')
  } finally {
    actionLoading.value[key] = false
  }
}

const grantAccess = (id: string) => {
  return runSupportAction(
    id,
    'grant-access',
    () => api.post(`/admin/psychologists/${id}/support/grant-access`, {}),
    'Acesso liberado com sucesso.',
  )
}

const completeOnboarding = (id: string) => {
  return runSupportAction(
    id,
    'complete-onboarding',
    () => api.post(`/admin/psychologists/${id}/support/complete-onboarding`, {}),
    'Onboarding concluido com sucesso.',
  )
}

const resetUI = (id: string) => {
  return runSupportAction(
    id,
    'reset-ui',
    () => api.post(`/admin/psychologists/${id}/support/reset-ui`, {}),
    'Preferencias de interface resetadas.',
  )
}

const applyDraftSubscriptionStatus = (person: PsychologistSummary) => {
  const status = subscriptionStatusDrafts.value[person.id] || normalizeSubscriptionStatus(person.subscription_status)
  if (status === normalizeSubscriptionStatus(person.subscription_status)) return

  return runSupportAction(
    person.id,
    'set-subscription',
    () => api.post(`/admin/psychologists/${person.id}/support/set-subscription`, { status }),
    'Status da assinatura atualizado.',
  )
}

const deletePsychologistAccount = (person: PsychologistSummary) => {
  const typed = window.prompt(`Para remover ${person.name}, digite EXCLUIR.`)
  if (typed !== 'EXCLUIR') return

  return runSupportAction(
    person.id,
    'delete-account',
    () => api.delete(`/admin/psychologists/${person.id}`),
    'Conta removida com sucesso.',
  )
}

const setDraftSubscriptionStatus = (id: string, value: unknown) => {
  const normalized = normalizeSubscriptionStatus(String(value || 'inactive'))
  subscriptionStatusDrafts.value[id] = normalized
}

const filteredPsychologists = computed(() => {
  const term = search.value.trim().toLowerCase()
  return psychologists.value.filter((person) => {
    const matchesSearch = !term || `${person.name} ${person.email} ${person.id}`.toLowerCase().includes(term)
    if (!matchesSearch) return false
    if (listFilter.value === 'needs_support') return person.requires_support
    if (listFilter.value === 'healthy') return !person.requires_support
    return true
  })
})

const supportQueue = computed(() => psychologists.value.filter((person) => person.requires_support).slice(0, 8))

const feedbackPendingQueue = computed(() => {
  return feedbackItems.value
    .filter((item) => String(item.status || 'pending_curation') === 'pending_curation')
    .slice(0, 6)
})

watch(
  () => route.query.filter,
  (value) => {
    const normalized = String(value || '').trim().toLowerCase()
    if (normalized === 'needs_support') listFilter.value = 'needs_support'
    else if (normalized === 'healthy') listFilter.value = 'healthy'
    else listFilter.value = 'all'
  },
  { immediate: true },
)

onMounted(() => {
  void fetchData()
})
</script>

<template>
  <main class="admin-page flex-1 flex flex-col gap-5 w-full">
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
      <div>
        <h2 class="text-2xl font-black text-slate-900 tracking-tight">Operacao e suporte</h2>
        <p class="text-slate-500 text-sm mt-1">Liberacao de contas, ajustes de onboarding e saneamento operacional.</p>
      </div>
      <Button class="rounded-full bg-slate-800 text-white shadow-md hover:bg-slate-700 hover:shadow-lg hover:-translate-y-px active:scale-95 transition-all duration-300" :disabled="isRefreshing" @click="fetchData(true)">
        <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': isRefreshing }" />
        Atualizar
      </Button>
    </header>

    <div v-if="isLoading" class="py-16 flex justify-center">
      <Spinner class="w-8 h-8" />
    </div>

    <template v-else>
      <section class="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card class="rounded-2xl border-none shadow-sm lg:col-span-2">
          <CardHeader>
            <CardTitle class="text-lg">Acessos de psicologos</CardTitle>
            <CardDescription>Use filtros para priorizar risco e aplique acoes de suporte.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div class="flex flex-col md:flex-row gap-2 md:items-center md:justify-between">
              <div class="relative w-full md:max-w-sm">
                <Search class="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <Input v-model="search" class="pl-9 rounded-xl" placeholder="Buscar por nome, email ou id" />
              </div>
              <div class="flex items-center gap-2">
                <Button variant="ghost" class="rounded-full" :class="{ 'bg-slate-100': listFilter === 'all' }" @click="listFilter = 'all'">Todos</Button>
                <Button variant="ghost" class="rounded-full" :class="{ 'bg-amber-100 text-amber-800': listFilter === 'needs_support' }" @click="listFilter = 'needs_support'">Suporte</Button>
                <Button variant="ghost" class="rounded-full" :class="{ 'bg-emerald-100 text-emerald-800': listFilter === 'healthy' }" @click="listFilter = 'healthy'">Saudaveis</Button>
              </div>
            </div>

            <div class="border border-slate-100 rounded-xl overflow-hidden">
              <div class="hidden lg:grid lg:grid-cols-[2fr_1fr_1fr_1fr_3fr] px-3 py-2 bg-slate-50 text-[11px] font-bold uppercase tracking-widest text-slate-500">
                <span>Psicologo</span>
                <span>Onboarding</span>
                <span>Assinatura</span>
                <span>Atualizado</span>
                <span>Acoes</span>
              </div>

              <div v-if="filteredPsychologists.length === 0" class="p-8 text-center text-slate-500 text-sm">
                Nenhum psicologo encontrado com os filtros atuais.
              </div>

              <div v-for="person in filteredPsychologists" :key="person.id" class="grid grid-cols-1 lg:grid-cols-[2fr_1fr_1fr_1fr_3fr] gap-2 px-3 py-3 border-t border-slate-100 first:border-t-0">
                <div>
                  <p class="font-bold text-slate-900 text-sm">{{ person.name }}</p>
                  <p class="text-xs text-slate-500">{{ person.email || person.id }}</p>
                </div>
                <Badge :variant="person.setup_completed ? 'default' : 'secondary'">{{ person.setup_completed ? 'Concluido' : 'Pendente' }}</Badge>
                <Badge :variant="subscriptionBadgeVariant(person.subscription_status)">{{ subscriptionStatusLabel(person.subscription_status) }}</Badge>
                <p class="text-xs text-slate-500">{{ formatDate(person.updated_at) }}</p>

                <div class="space-y-2">
                  <div class="flex flex-wrap gap-2">
                    <Button size="sm" class="rounded-full" :disabled="isActionBusy(person.id, 'grant-access')" @click="grantAccess(person.id)">
                      Liberar
                    </Button>
                    <Button size="sm" variant="outline" class="rounded-full" :disabled="isActionBusy(person.id, 'complete-onboarding')" @click="completeOnboarding(person.id)">
                      Concluir onboarding
                    </Button>
                    <Button size="sm" variant="outline" class="rounded-full" :disabled="isActionBusy(person.id, 'reset-ui')" @click="resetUI(person.id)">
                      Reset UI
                    </Button>
                  </div>

                  <div class="flex flex-wrap gap-2 items-center">
                    <Select :model-value="subscriptionStatusDrafts[person.id]" @update:model-value="(value) => setDraftSubscriptionStatus(person.id, value)">
                      <SelectTrigger class="h-8 min-w-[160px] rounded-full bg-white">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem v-for="status in subscriptionStatusOptions" :key="status.value" :value="status.value">{{ status.label }}</SelectItem>
                      </SelectContent>
                    </Select>

                    <Button
                      size="sm"
                      variant="outline"
                      class="rounded-full"
                      :disabled="isActionBusy(person.id, 'set-subscription') || subscriptionStatusDrafts[person.id] === normalizeSubscriptionStatus(person.subscription_status)"
                      @click="applyDraftSubscriptionStatus(person)"
                    >
                      Aplicar assinatura
                    </Button>

                    <Button size="sm" variant="destructive" class="rounded-full" :disabled="isActionBusy(person.id, 'delete-account')" @click="deletePsychologistAccount(person)">
                      <Trash2 class="w-3.5 h-3.5 mr-1" />
                      Excluir
                    </Button>
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-2xl border-none shadow-sm h-fit">
          <CardHeader>
            <CardTitle class="text-lg">Fila operacional</CardTitle>
            <CardDescription>Acompanhamento rapido de risco operacional.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Suporte ativo</p>
              <p class="text-2xl font-black text-slate-900 mt-1">{{ supportQueue.length }}</p>
            </div>

            <div v-for="item in supportQueue" :key="item.id" class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="font-semibold text-sm text-slate-900">{{ item.name }}</p>
              <p class="text-xs text-slate-500">{{ item.email || item.id }}</p>
              <p class="text-xs text-slate-600 mt-2 flex items-center gap-1">
                <Activity class="w-3.5 h-3.5" />
                setup: <strong>{{ item.setup_completed ? 'ok' : 'pendente' }}</strong>
              </p>
            </div>

            <div class="pt-2 border-t border-slate-100">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500 mb-2">Feedback pendente</p>
              <div v-if="feedbackPendingQueue.length === 0" class="text-xs text-slate-500">Nenhum feedback pendente.</div>
              <div v-for="item in feedbackPendingQueue" :key="item.id" class="rounded-xl border border-slate-100 bg-white p-3 mb-2 last:mb-0">
                <p class="text-xs font-semibold text-slate-900">{{ item.user_comment || item.content || 'Feedback sem comentario.' }}</p>
                <p class="text-[11px] text-slate-500 mt-1">{{ item.path || 'Sem rota' }}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </section>
    </template>
  </main>
</template>
