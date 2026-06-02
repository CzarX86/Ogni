<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Spinner } from '@/components/ui/spinner'
import Badge from '@/components/ui/badge'
import { RefreshCcw } from 'lucide-vue-next'

interface PsychologistSummary {
  id: string
  name: string
  email: string
  setup_completed: boolean
  updated_at?: string | null
  created_at?: string | null
  requires_support: boolean
}

const isLoading = ref(true)
const isRefreshing = ref(false)
const actionLoading = ref<Record<string, boolean>>({})
const psychologists = ref<PsychologistSummary[]>([])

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

const onboardingDurationsMinutes = computed(() => {
  return psychologists.value
    .filter((item) => item.setup_completed && item.created_at && item.updated_at)
    .map((item) => {
      const createdAt = parseDateLike(item.created_at)
      const updatedAt = parseDateLike(item.updated_at)
      if (!createdAt || !updatedAt) return null
      const diffMinutes = (updatedAt.getTime() - createdAt.getTime()) / (1000 * 60)
      if (!Number.isFinite(diffMinutes) || diffMinutes <= 0 || diffMinutes > 60 * 24 * 7) return null
      return diffMinutes
    })
    .filter((value): value is number => value !== null)
})

const computePercentile = (values: number[], percentile: number): number | null => {
  if (!values.length) return null
  const sorted = [...values].sort((a, b) => a - b)
  const position = (sorted.length - 1) * percentile
  const lower = Math.floor(position)
  const upper = Math.ceil(position)
  if (lower === upper) return sorted[lower]
  const weight = position - lower
  return sorted[lower] + (sorted[upper] - sorted[lower]) * weight
}

const onboardingMetrics = computed(() => {
  const now = Date.now()
  const dayMs = 24 * 60 * 60 * 1000
  const new24h = psychologists.value.filter((item) => {
    const createdAt = parseDateLike(item.created_at)
    return createdAt ? now - createdAt.getTime() <= dayMs : false
  }).length
  const new7d = psychologists.value.filter((item) => {
    const createdAt = parseDateLike(item.created_at)
    return createdAt ? now - createdAt.getTime() <= dayMs * 7 : false
  }).length

  const completed = psychologists.value.filter((item) => item.setup_completed).length
  const dropoff = psychologists.value.filter((item) => !item.setup_completed).length
  const abandoned24h = psychologists.value.filter((item) => {
    const createdAt = parseDateLike(item.created_at)
    if (!createdAt || item.setup_completed) return false
    return now - createdAt.getTime() > dayMs
  }).length

  const completionRate = psychologists.value.length ? Math.round((completed / psychologists.value.length) * 100) : 0
  const p50 = computePercentile(onboardingDurationsMinutes.value, 0.5)
  const p95 = computePercentile(onboardingDurationsMinutes.value, 0.95)

  return {
    new24h,
    new7d,
    completed,
    dropoff,
    abandoned24h,
    completionRate,
    p50,
    p95,
    sample: onboardingDurationsMinutes.value.length,
  }
})

const onboardingPendingQueue = computed(() => {
  return psychologists.value
    .filter((item) => !item.setup_completed)
    .sort((a, b) => {
      const aDate = parseDateLike(a.created_at)?.getTime() || 0
      const bDate = parseDateLike(b.created_at)?.getTime() || 0
      return bDate - aDate
    })
    .slice(0, 30)
})

const fetchPsychologists = async () => {
  const data = await api.get('/admin/psychologists', { params: { limit: 300 } })
  psychologists.value = Array.isArray(data) ? data : []
}

const fetchData = async (refresh = false) => {
  try {
    if (refresh) isRefreshing.value = true
    else isLoading.value = true
    await fetchPsychologists()
  } catch (error: any) {
    console.error('Failed to load onboarding analytics:', error)
    toast.error(error?.message || 'Falha ao carregar analytics de onboarding.')
  } finally {
    isLoading.value = false
    isRefreshing.value = false
  }
}

const runAction = async (id: string, action: string, request: () => Promise<any>, successMessage: string) => {
  const key = `${id}:${action}`
  try {
    actionLoading.value[key] = true
    await request()
    toast.success(successMessage)
    await fetchData(true)
  } catch (error: any) {
    console.error(`Failed action (${action}):`, error)
    toast.error(error?.message || 'Falha ao executar acao de onboarding.')
  } finally {
    actionLoading.value[key] = false
  }
}

const completeOnboarding = (id: string) => {
  return runAction(
    id,
    'complete-onboarding',
    () => api.post(`/admin/psychologists/${id}/support/complete-onboarding`, {}),
    'Onboarding marcado como concluido.',
  )
}

const isActionBusy = (id: string, action: string) => actionLoading.value[`${id}:${action}`] === true

onMounted(() => {
  void fetchData()
})
</script>

<template>
  <main class="admin-page flex-1 flex flex-col gap-5 w-full">
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
      <div>
        <h2 class="text-2xl font-black text-slate-900 tracking-tight">Onboarding</h2>
        <p class="text-slate-500 text-sm mt-1">Acompanhe velocidade, desistencias e pendencias da jornada de cadastro.</p>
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
      <section class="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-8 gap-3">
        <Card class="rounded-2xl border-none shadow-sm">
          <CardContent class="p-3">
            <p class="text-[10px] uppercase tracking-widest font-bold text-slate-500">Novos 24h</p>
            <p class="text-lg font-black text-slate-900 mt-1">{{ onboardingMetrics.new24h }}</p>
          </CardContent>
        </Card>
        <Card class="rounded-2xl border-none shadow-sm">
          <CardContent class="p-3">
            <p class="text-[10px] uppercase tracking-widest font-bold text-slate-500">Novos 7d</p>
            <p class="text-lg font-black text-slate-900 mt-1">{{ onboardingMetrics.new7d }}</p>
          </CardContent>
        </Card>
        <Card class="rounded-2xl border-none shadow-sm">
          <CardContent class="p-3">
            <p class="text-[10px] uppercase tracking-widest font-bold text-slate-500">Concluidos</p>
            <p class="text-lg font-black text-slate-900 mt-1">{{ onboardingMetrics.completed }}</p>
          </CardContent>
        </Card>
        <Card class="rounded-2xl border-none shadow-sm">
          <CardContent class="p-3">
            <p class="text-[10px] uppercase tracking-widest font-bold text-slate-500">Dropoff</p>
            <p class="text-lg font-black text-amber-700 mt-1">{{ onboardingMetrics.dropoff }}</p>
          </CardContent>
        </Card>
        <Card class="rounded-2xl border-none shadow-sm">
          <CardContent class="p-3">
            <p class="text-[10px] uppercase tracking-widest font-bold text-slate-500">Abandono 24h</p>
            <p class="text-lg font-black text-amber-700 mt-1">{{ onboardingMetrics.abandoned24h }}</p>
          </CardContent>
        </Card>
        <Card class="rounded-2xl border-none shadow-sm">
          <CardContent class="p-3">
            <p class="text-[10px] uppercase tracking-widest font-bold text-slate-500">Conclusao %</p>
            <p class="text-lg font-black text-slate-900 mt-1">{{ onboardingMetrics.completionRate }}%</p>
          </CardContent>
        </Card>
        <Card class="rounded-2xl border-none shadow-sm">
          <CardContent class="p-3">
            <p class="text-[10px] uppercase tracking-widest font-bold text-slate-500">Tempo p50</p>
            <p class="text-lg font-black text-slate-900 mt-1">{{ onboardingMetrics.p50 ? `${onboardingMetrics.p50.toFixed(1)}m` : '-' }}</p>
          </CardContent>
        </Card>
        <Card class="rounded-2xl border-none shadow-sm">
          <CardContent class="p-3">
            <p class="text-[10px] uppercase tracking-widest font-bold text-slate-500">Tempo p95</p>
            <p class="text-lg font-black text-slate-900 mt-1">{{ onboardingMetrics.p95 ? `${onboardingMetrics.p95.toFixed(1)}m` : '-' }}</p>
          </CardContent>
        </Card>
      </section>

      <section class="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card class="rounded-2xl border-none shadow-sm xl:col-span-2">
          <CardHeader>
            <CardTitle class="text-lg">Pendencias de onboarding</CardTitle>
            <CardDescription>Contas em setup inicial para priorizacao da equipe.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-2">
            <div v-if="onboardingPendingQueue.length === 0" class="rounded-xl border border-emerald-100 bg-emerald-50 p-4 text-sm text-emerald-800">
              Nenhuma pendencia de onboarding no momento.
            </div>
            <div
              v-for="person in onboardingPendingQueue"
              :key="person.id"
              class="p-3 rounded-xl border border-slate-100 bg-slate-50/70 flex flex-col md:flex-row md:items-center md:justify-between gap-2"
            >
              <div>
                <p class="font-semibold text-slate-900 text-sm">{{ person.name }}</p>
                <p class="text-xs text-slate-500">{{ person.email || person.id }}</p>
                <p class="text-[11px] text-slate-500 mt-1">Criado em {{ formatDate(person.created_at) }}</p>
              </div>
              <div class="flex items-center gap-2">
                <Badge variant="secondary">Pendente</Badge>
                <Button size="sm" class="rounded-full" :disabled="isActionBusy(person.id, 'complete-onboarding')" @click="completeOnboarding(person.id)">
                  Concluir onboarding
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-2xl border-none shadow-sm h-fit">
          <CardHeader>
            <CardTitle class="text-lg">Amostra de tempo</CardTitle>
            <CardDescription>Base utilizada para p50/p95 de cadastro.</CardDescription>
          </CardHeader>
          <CardContent>
            <p class="text-3xl font-black text-slate-900">{{ onboardingMetrics.sample }}</p>
            <p class="text-xs text-slate-500 mt-1">cadastros completos com datas validas.</p>
          </CardContent>
        </Card>
      </section>
    </template>
  </main>
</template>
