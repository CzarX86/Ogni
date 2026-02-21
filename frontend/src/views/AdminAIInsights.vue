<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Badge from '@/components/ui/badge.vue'
import { Spinner } from '@/components/ui/spinner'
import {
  Bot,
  RefreshCcw,
  Brain,
  Coins,
  Activity,
  AlertTriangle,
  Workflow,
  BarChart3,
} from 'lucide-vue-next'

type RiskSeverity = 'info' | 'warning' | 'danger'

interface AIInsightsPayload {
  window_days: number
  generated_at: string
  totals: {
    calls: number
    tokens: number
    cost_usd: number
    cost_brl: number
    tenants_active: number
    automations_calls: number
    avg_tokens_per_call: number
  }
  models: Array<{
    model: string
    calls: number
    tokens: number
    cost_usd: number
    share_pct: number
  }>
  features: Array<{
    feature: string
    calls: number
    tokens: number
    share_pct: number
  }>
  automations: Array<{
    name: string
    calls: number
    tokens: number
    share_pct: number
  }>
  call_types: Array<{
    type: string
    calls: number
    share_pct: number
  }>
  daily_trend: Array<{
    date: string
    calls: number
    tokens: number
    cost_usd: number
  }>
  risk_flags: Array<{
    id: string
    severity: RiskSeverity
    title: string
    detail: string
  }>
}

const isLoading = ref(true)
const isRefreshing = ref(false)
const days = ref('30')
const payload = ref<AIInsightsPayload | null>(null)

const loadInsights = async (refresh = false) => {
  try {
    if (refresh) isRefreshing.value = true
    else isLoading.value = true

    const res = await api.get('/admin/ai/insights', { params: { days: Number(days.value || '30') } })
    payload.value = res
  } catch (error: any) {
    console.error('Failed to load admin AI insights:', error)
    payload.value = null
    toast.error(error?.message || 'Não foi possível carregar métricas da IA neste momento.')
  } finally {
    isLoading.value = false
    isRefreshing.value = false
  }
}

const kpiCards = computed(() => {
  if (!payload.value) return []
  return [
    { id: 'tokens', label: 'Tokens totais', value: payload.value.totals.tokens.toLocaleString('pt-BR'), icon: Brain },
    { id: 'calls', label: 'Chamadas IA', value: payload.value.totals.calls.toLocaleString('pt-BR'), icon: Activity },
    { id: 'cost', label: 'Custo estimado', value: payload.value.totals.cost_brl.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' }), icon: Coins },
    { id: 'tenants', label: 'Tenants ativos', value: payload.value.totals.tenants_active.toLocaleString('pt-BR'), icon: Bot },
    { id: 'avg', label: 'Média tokens/chamada', value: payload.value.totals.avg_tokens_per_call.toLocaleString('pt-BR'), icon: BarChart3 },
  ]
})

const maxDailyTokens = computed(() => {
  if (!payload.value?.daily_trend?.length) return 1
  return Math.max(...payload.value.daily_trend.map((item) => item.tokens), 1)
})

const topModel = computed(() => payload.value?.models?.[0] || null)

const riskToneClass = (severity: RiskSeverity) => {
  if (severity === 'danger') return 'border-red-200 bg-red-50'
  if (severity === 'warning') return 'border-amber-200 bg-amber-50'
  return 'border-blue-200 bg-blue-50'
}

const formatDay = (raw: string) => {
  const date = new Date(raw)
  if (Number.isNaN(date.getTime())) return raw
  return date.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' })
}

onMounted(() => {
  void loadInsights()
})
</script>

<template>
  <main class="ai-insights-page flex-1 flex flex-col gap-6 w-full">
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div>
        <h2 class="text-3xl font-bold text-slate-900 tracking-tight">Inteligência IA</h2>
        <p class="text-slate-500 text-sm mt-1">Consumo, modelos, automações e risco operacional da camada de IA.</p>
      </div>

      <div class="flex items-center gap-2">
        <Select v-model="days">
          <SelectTrigger class="w-32 rounded-full bg-white">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="7">7 dias</SelectItem>
            <SelectItem value="30">30 dias</SelectItem>
            <SelectItem value="90">90 dias</SelectItem>
          </SelectContent>
        </Select>
        <Button variant="outline" class="rounded-full" :disabled="isRefreshing" @click="loadInsights(true)">
          <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': isRefreshing }" />
          Atualizar
        </Button>
      </div>
    </header>

    <div v-if="isLoading" class="py-20 flex justify-center">
      <Spinner class="w-8 h-8" />
    </div>

    <template v-else-if="payload">
      <section class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <Card v-for="item in kpiCards" :key="item.id" class="rounded-3xl border-none shadow-sm">
          <CardContent class="p-5">
            <div class="flex items-start justify-between gap-3">
              <div>
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">{{ item.label }}</p>
                <p class="ai-kpi-value text-2xl font-black text-slate-900 mt-2">{{ item.value }}</p>
              </div>
              <div class="w-9 h-9 rounded-2xl bg-slate-100 text-slate-700 flex items-center justify-center">
                <component :is="item.icon" class="w-4 h-4" />
              </div>
            </div>
          </CardContent>
        </Card>
      </section>

      <section class="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <Card class="rounded-3xl border-none shadow-sm xl:col-span-2">
          <CardHeader>
            <CardTitle class="text-xl">Modelos mais utilizados</CardTitle>
            <CardDescription>Participação por volume de chamadas e tokens.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div
              v-for="model in payload.models"
              :key="model.model"
              class="rounded-2xl border border-slate-100 bg-slate-50/70 p-4"
            >
              <div class="flex items-center justify-between gap-3">
                <p class="font-semibold text-slate-900">{{ model.model }}</p>
                <Badge variant="secondary">{{ model.share_pct }}%</Badge>
              </div>
              <p class="text-xs text-slate-600 mt-1">
                {{ model.calls.toLocaleString('pt-BR') }} chamadas • {{ model.tokens.toLocaleString('pt-BR') }} tokens
              </p>
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-xl">Modelo preferido</CardTitle>
            <CardDescription>Maior participação no período selecionado.</CardDescription>
          </CardHeader>
          <CardContent>
            <div v-if="topModel" class="rounded-2xl border border-slate-100 bg-slate-50 p-5">
              <p class="text-sm font-black text-slate-900">{{ topModel.model }}</p>
              <p class="text-xs text-slate-600 mt-2">{{ topModel.share_pct }}% das chamadas totais</p>
              <p class="text-xs text-slate-500 mt-1">{{ topModel.calls.toLocaleString('pt-BR') }} chamadas</p>
            </div>
            <div v-else class="text-sm text-slate-500">Sem dados de modelos.</div>
          </CardContent>
        </Card>
      </section>

      <section class="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-xl">Funcionalidades mais usadas</CardTitle>
            <CardDescription>Superfícies de IA com maior uso.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-2">
            <div v-for="item in payload.features.slice(0, 6)" :key="item.feature" class="rounded-xl border border-slate-100 bg-slate-50 px-3 py-2">
              <p class="text-sm font-semibold text-slate-800">{{ item.feature }}</p>
              <p class="text-xs text-slate-500">{{ item.calls }} chamadas • {{ item.share_pct }}%</p>
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-xl">Automações mais usadas</CardTitle>
            <CardDescription>Fluxos automáticos e rotinas background.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-2">
            <div v-for="item in payload.automations.slice(0, 6)" :key="item.name" class="rounded-xl border border-slate-100 bg-slate-50 px-3 py-2">
              <p class="text-sm font-semibold text-slate-800">{{ item.name }}</p>
              <p class="text-xs text-slate-500">{{ item.calls }} execuções • {{ item.share_pct }}%</p>
            </div>
            <div class="pt-2 border-t border-slate-100 text-xs text-slate-600 flex items-center gap-2">
              <Workflow class="w-3.5 h-3.5" />
              {{ payload.totals.automations_calls.toLocaleString('pt-BR') }} chamadas automáticas na janela.
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-xl">Comportamentos de risco</CardTitle>
            <CardDescription>Desvios e sinais disruptivos que pedem revisão.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-2">
            <div v-if="payload.risk_flags.length === 0" class="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
              Nenhum risco relevante detectado no período.
            </div>
            <div
              v-for="risk in payload.risk_flags"
              :key="risk.id"
              :class="['rounded-xl border p-3', riskToneClass(risk.severity)]"
            >
              <p class="text-sm font-semibold text-slate-900 flex items-center gap-2">
                <AlertTriangle class="w-4 h-4" />
                {{ risk.title }}
              </p>
              <p class="text-xs text-slate-600 mt-1">{{ risk.detail }}</p>
            </div>
          </CardContent>
        </Card>
      </section>

      <section>
        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-xl">Tendência diária de tokens</CardTitle>
            <CardDescription>Variação de volume para detectar picos ou queda de uso.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-2">
            <div v-for="day in payload.daily_trend" :key="day.date" class="grid grid-cols-[64px_1fr_auto] items-center gap-3">
              <p class="text-xs text-slate-500">{{ formatDay(day.date) }}</p>
              <div class="h-3 rounded-full bg-slate-100 overflow-hidden">
                <div class="h-full bg-slate-900 rounded-full" :style="{ width: `${Math.max(4, (day.tokens / maxDailyTokens) * 100)}%` }"></div>
              </div>
              <p class="text-xs font-semibold text-slate-700">{{ day.tokens.toLocaleString('pt-BR') }}</p>
            </div>
          </CardContent>
        </Card>
      </section>
    </template>

    <Card v-else class="rounded-3xl border-none shadow-sm">
      <CardHeader>
        <CardTitle class="text-xl">Métricas indisponíveis</CardTitle>
        <CardDescription>Não foi possível carregar os dados reais da IA para o período selecionado.</CardDescription>
      </CardHeader>
      <CardContent>
        <Button variant="outline" class="rounded-full" :disabled="isRefreshing" @click="loadInsights(true)">
          <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': isRefreshing }" />
          Atualizar
        </Button>
      </CardContent>
    </Card>
  </main>
</template>

<style scoped>
.ai-insights-page :deep([data-slot='card']) {
  border-radius: 1.25rem;
  padding-block: 0.9rem;
  gap: 0.85rem;
}

.ai-insights-page :deep([data-slot='card-header']),
.ai-insights-page :deep([data-slot='card-content']) {
  padding-inline: 1rem;
}

.ai-insights-page :deep([data-slot='card-header']) {
  gap: 0.4rem;
}

.ai-insights-page :deep(.ai-kpi-value) {
  font-size: 1.45rem;
  line-height: 1.1;
}

:global(html[data-ui-density='compact']) .ai-insights-page {
  gap: 0.9rem;
}

:global(html[data-ui-density='compact']) .ai-insights-page :deep([data-slot='card']) {
  border-radius: 1rem;
  padding-block: 0.68rem;
  gap: 0.68rem;
}

:global(html[data-ui-density='compact']) .ai-insights-page :deep([data-slot='card-header']),
:global(html[data-ui-density='compact']) .ai-insights-page :deep([data-slot='card-content']) {
  padding-inline: 0.78rem;
}

:global(html[data-ui-density='compact']) .ai-insights-page :deep(.ai-kpi-value) {
  font-size: 1.25rem;
}
</style>
