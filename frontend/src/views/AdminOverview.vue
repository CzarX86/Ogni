<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Spinner } from '@/components/ui/spinner'
import Badge from '@/components/ui/badge'
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock3,
  LifeBuoy,
  MessageSquareWarning,
  RefreshCcw,
  ShieldCheck,
  Users,
} from 'lucide-vue-next'

type AttentionTone = 'danger' | 'warning' | 'info'
type HealthPointStatus = 'success' | 'warning' | 'error'

interface SupportItem {
  id: string
  name: string
  email: string
  setup_completed: boolean
  subscription_status: string
  updated_at?: string | null
}

interface FeedbackItem {
  id: string
  content: string
  path?: string
  timestamp?: string
}

interface ControlCenterPayload {
  generated_at: string
  window_days: number
  overview: {
    total_psychologists: number
    active_in_window: number
    support_pending: number
    feedback_pending: number
    subscription_status: Record<string, number>
  }
  onboarding_metrics: {
    new_24h: number
    new_7d: number
    completed: number
    dropoff: number
    abandoned_24h: number
    completion_rate: number
    duration_p50_minutes: number | null
    duration_p95_minutes: number | null
  }
  system_health: {
    database: { status: string; error?: string | null }
    apis: { status: string; error?: string | null }
    health_checks: { passed: number; total: number }
    evolution_api: {
      status: string
      last_check?: string
      error?: string | null
      last_tests?: Array<{
        status?: string
        checked_at?: string
        error?: string
        details?: string
      }>
    }
  }
  queues: {
    support_pending: number
    feedback_pending: number
    approvals_pending: number
    tool_errors_24h: number
    support_top: SupportItem[]
    feedback_top: FeedbackItem[]
  }
  attention_items: Array<{
    id: string
    tone: AttentionTone
    title: string
    detail: string
    path?: string
  }>
}

const router = useRouter()
const isLoading = ref(true)
const isRefreshing = ref(false)
const payload = ref<ControlCenterPayload | null>(null)
const hoveredWhatsappTestId = ref<string | null>(null)

const loadControlCenter = async (refresh = false) => {
  try {
    if (refresh) isRefreshing.value = true
    else isLoading.value = true
    payload.value = await api.get('/admin/control-center', { params: { days: 7 } })
  } catch (error: any) {
    console.error('Failed to load admin control center:', error)
    toast.error(error?.message || 'Falha ao carregar dados de operação do admin.')
    payload.value = null
  } finally {
    isLoading.value = false
    isRefreshing.value = false
  }
}

const normalizeHealthStatus = (value: string | undefined): HealthPointStatus => {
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

const formatDateCompact = (value?: string | null) => {
  if (!value) return 'Sem registro'
  const parsed = new Date(value)
  if (Number.isNaN(parsed.getTime())) return 'Sem registro'
  return parsed.toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

const metricCards = computed(() => {
  if (!payload.value) return []
  return [
    {
      id: 'total',
      label: 'Psicologos cadastrados',
      value: payload.value.overview.total_psychologists,
      icon: Users,
      tone: 'text-slate-900 bg-slate-100',
    },
    {
      id: 'support',
      label: 'Pendencias de suporte',
      value: payload.value.overview.support_pending,
      icon: LifeBuoy,
      tone: 'text-amber-700 bg-amber-100',
    },
    {
      id: 'checks',
      label: 'Health checks',
      value: `${payload.value.system_health.health_checks.passed}/${payload.value.system_health.health_checks.total}`,
      icon: ShieldCheck,
      tone: 'text-emerald-700 bg-emerald-100',
    },
    {
      id: 'feedback',
      label: 'Feedback pendente',
      value: payload.value.overview.feedback_pending,
      icon: MessageSquareWarning,
      tone: 'text-indigo-700 bg-indigo-100',
    },
  ]
})

const whatsappHealthTests = computed(() => {
  return (payload.value?.system_health.evolution_api.last_tests || []).slice(-5).map((item, index) => ({
    id: `test-${index}`,
    checkedAt: item.checked_at,
    detail: item.error || item.details || 'Teste automatico executado.',
    status: normalizeHealthStatus(item.status),
  }))
})

const hoveredWhatsappTest = computed(() => {
  return whatsappHealthTests.value.find((item) => item.id === hoveredWhatsappTestId.value) || null
})

const goToPath = (path?: string) => {
  if (!path) return
  void router.push(path)
}

const toneClass = (tone: AttentionTone) => {
  if (tone === 'danger') return 'border-red-200 bg-red-50'
  if (tone === 'warning') return 'border-amber-200 bg-amber-50'
  return 'border-blue-200 bg-blue-50'
}

onMounted(() => {
  void loadControlCenter()
})
</script>

<template>
  <main class="admin-page flex-1 flex flex-col gap-5 w-full">
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
      <div>
        <h2 class="text-2xl font-black text-slate-900 tracking-tight">Control Center Admin</h2>
        <p class="text-slate-500 text-sm mt-1">
          Leitura operacional em 30 segundos.
          <span v-if="payload">Atualizado em {{ formatDateCompact(payload.generated_at) }}.</span>
        </p>
      </div>
      <div class="flex items-center gap-2 flex-wrap">
        <Button variant="outline" class="rounded-full" @click="router.push('/admin/operations?filter=needs_support')">
          Abrir suporte
        </Button>
        <Button variant="outline" class="rounded-full" @click="router.push('/admin/integrations')">
          Abrir integracoes
        </Button>
        <Button variant="outline" class="rounded-full" @click="router.push('/curator')">
          Abrir curadoria
        </Button>
        <Button class="rounded-full bg-slate-800 text-white shadow-md hover:bg-slate-700 hover:shadow-lg hover:-translate-y-px active:scale-95 transition-all duration-300" :disabled="isRefreshing" @click="loadControlCenter(true)">
          <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': isRefreshing }" />
          Atualizar
        </Button>
      </div>
    </header>

    <div v-if="isLoading" class="py-16 flex justify-center">
      <Spinner class="w-8 h-8" />
    </div>

    <template v-else-if="payload">
      <section class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3">
        <Card v-for="metric in metricCards" :key="metric.id" class="rounded-2xl border-none shadow-sm">
          <CardContent class="p-4">
            <div class="flex items-start justify-between gap-3">
              <div>
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">{{ metric.label }}</p>
                <p class="text-2xl font-black text-slate-900 mt-1">{{ metric.value }}</p>
              </div>
              <div :class="['w-9 h-9 rounded-xl flex items-center justify-center', metric.tone]">
                <component :is="metric.icon" class="w-4 h-4" />
              </div>
            </div>
          </CardContent>
        </Card>
      </section>

      <section class="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card class="rounded-2xl border-none shadow-sm xl:col-span-2">
          <CardHeader>
            <CardTitle class="text-lg">Atencao agora</CardTitle>
            <CardDescription>Itens prioritarios que exigem acao operacional.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-2">
            <div v-if="payload.attention_items.length === 0" class="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
              Nenhuma pendencia critica neste momento.
            </div>
            <button
              v-for="item in payload.attention_items"
              :key="item.id"
              type="button"
              :class="['w-full text-left rounded-xl border p-3 transition-colors hover:bg-white', toneClass(item.tone)]"
              @click="goToPath(item.path)"
            >
              <div class="flex items-start gap-2">
                <AlertTriangle class="w-4 h-4 mt-0.5 text-slate-600" />
                <div>
                  <p class="text-sm font-semibold text-slate-900">{{ item.title }}</p>
                  <p class="text-xs text-slate-600 mt-1">{{ item.detail }}</p>
                </div>
              </div>
            </button>
          </CardContent>
        </Card>

        <Card class="rounded-2xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-lg">Filas</CardTitle>
            <CardDescription>Volumes que indicam carga operacional.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Suporte</p>
              <p class="text-xl font-black text-slate-900 mt-1">{{ payload.queues.support_pending }}</p>
            </div>
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Feedback pendente</p>
              <p class="text-xl font-black text-slate-900 mt-1">{{ payload.queues.feedback_pending }}</p>
            </div>
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Aprovacoes HL</p>
              <p class="text-xl font-black text-slate-900 mt-1">{{ payload.queues.approvals_pending }}</p>
            </div>
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Erros de tools (24h)</p>
              <p class="text-xl font-black text-slate-900 mt-1">{{ payload.queues.tool_errors_24h }}</p>
            </div>
          </CardContent>
        </Card>
      </section>

      <section class="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card class="rounded-2xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-lg">Saude da plataforma</CardTitle>
            <CardDescription>Banco, APIs e checks criticos.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-2">
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <div class="flex items-center justify-between">
                <p class="text-xs font-semibold text-slate-700">Banco de dados</p>
                <Badge :variant="payload.system_health.database.status === 'up' ? 'default' : 'secondary'">
                  {{ payload.system_health.database.status === 'up' ? 'Ativo' : 'Atencao' }}
                </Badge>
              </div>
              <p class="text-xs text-slate-500 mt-1">{{ payload.system_health.database.error || 'Conectividade operacional normal.' }}</p>
            </div>
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <div class="flex items-center justify-between">
                <p class="text-xs font-semibold text-slate-700">APIs internas</p>
                <Badge :variant="payload.system_health.apis.status === 'up' ? 'default' : 'secondary'">
                  {{ payload.system_health.apis.status === 'up' ? 'Saudaveis' : 'Atencao' }}
                </Badge>
              </div>
              <p class="text-xs text-slate-500 mt-1">{{ payload.system_health.apis.error || 'Sem degradacao relevante.' }}</p>
            </div>
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3 flex items-center justify-between">
              <div>
                <p class="text-xs font-semibold text-slate-700">Health checks</p>
                <p class="text-xl font-black text-slate-900 mt-1">
                  {{ payload.system_health.health_checks.passed }}/{{ payload.system_health.health_checks.total }}
                </p>
              </div>
              <CheckCircle2 class="w-5 h-5 text-emerald-600" />
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-2xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-lg">WhatsApp API</CardTitle>
            <CardDescription>Ultimos 5 testes automaticos da Evolution API.</CardDescription>
          </CardHeader>
          <CardContent>
            <div v-if="whatsappHealthTests.length > 0" class="relative mt-1">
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
            <div v-else class="rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs text-slate-500">
              Sem historico de testes recentes disponivel.
            </div>
            <div v-if="hoveredWhatsappTest" class="mt-3 rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-xs font-semibold text-slate-800">{{ formatDateCompact(hoveredWhatsappTest.checkedAt) }}</p>
              <p class="text-xs text-slate-600 mt-1">{{ hoveredWhatsappTest.detail }}</p>
            </div>
            <p class="text-xs text-slate-500 mt-3 flex items-center gap-1.5">
              <Clock3 class="w-3.5 h-3.5" />
              Ultimo check: {{ formatDateCompact(payload.system_health.evolution_api.last_check) }}
            </p>
          </CardContent>
        </Card>

        <Card class="rounded-2xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-lg">Funil de cadastro</CardTitle>
            <CardDescription>Velocidade e risco de abandono no onboarding.</CardDescription>
          </CardHeader>
          <CardContent class="grid grid-cols-2 gap-2">
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-[10px] uppercase tracking-widest font-bold text-slate-500">Novos 24h</p>
              <p class="text-lg font-black text-slate-900 mt-1">{{ payload.onboarding_metrics.new_24h }}</p>
            </div>
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-[10px] uppercase tracking-widest font-bold text-slate-500">Novos 7d</p>
              <p class="text-lg font-black text-slate-900 mt-1">{{ payload.onboarding_metrics.new_7d }}</p>
            </div>
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-[10px] uppercase tracking-widest font-bold text-slate-500">Conclusao</p>
              <p class="text-lg font-black text-slate-900 mt-1">{{ payload.onboarding_metrics.completion_rate }}%</p>
            </div>
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-[10px] uppercase tracking-widest font-bold text-slate-500">Abandono 24h</p>
              <p class="text-lg font-black text-amber-700 mt-1">{{ payload.onboarding_metrics.abandoned_24h }}</p>
            </div>
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-[10px] uppercase tracking-widest font-bold text-slate-500">Tempo p50</p>
              <p class="text-lg font-black text-slate-900 mt-1">{{ payload.onboarding_metrics.duration_p50_minutes ? `${payload.onboarding_metrics.duration_p50_minutes.toFixed(1)}m` : '-' }}</p>
            </div>
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-[10px] uppercase tracking-widest font-bold text-slate-500">Tempo p95</p>
              <p class="text-lg font-black text-slate-900 mt-1">{{ payload.onboarding_metrics.duration_p95_minutes ? `${payload.onboarding_metrics.duration_p95_minutes.toFixed(1)}m` : '-' }}</p>
            </div>
          </CardContent>
        </Card>
      </section>

      <section class="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <Card class="rounded-2xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-lg">Top suporte</CardTitle>
            <CardDescription>Contas com maior probabilidade de intervencao.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-2">
            <div v-if="payload.queues.support_top.length === 0" class="text-sm text-slate-500">Nenhuma conta pendente agora.</div>
            <div v-for="item in payload.queues.support_top" :key="item.id" class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <div class="flex items-start justify-between gap-2">
                <div>
                  <p class="text-sm font-semibold text-slate-900">{{ item.name }}</p>
                  <p class="text-xs text-slate-500 mt-0.5">{{ item.email || item.id }}</p>
                </div>
                <Badge variant="secondary">Suporte</Badge>
              </div>
              <p class="text-xs text-slate-600 mt-2 flex items-center gap-1">
                <Activity class="w-3.5 h-3.5" />
                setup: <strong>{{ item.setup_completed ? 'ok' : 'pendente' }}</strong>
              </p>
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-2xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-lg">Top feedback pendente</CardTitle>
            <CardDescription>Itens para curadoria imediata.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-2">
            <div v-if="payload.queues.feedback_top.length === 0" class="text-sm text-slate-500">Nenhum feedback pendente.</div>
            <div v-for="item in payload.queues.feedback_top" :key="item.id" class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-xs font-semibold text-slate-900">{{ item.content || 'Feedback sem comentario.' }}</p>
              <p class="text-[11px] text-slate-500 mt-1">
                {{ item.path || 'Sem rota' }} • {{ formatDateCompact(item.timestamp) }}
              </p>
            </div>
          </CardContent>
        </Card>
      </section>
    </template>
  </main>
</template>
