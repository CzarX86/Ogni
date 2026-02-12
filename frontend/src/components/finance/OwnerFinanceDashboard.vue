<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import Badge from '@/components/ui/badge.vue'
import { RefreshCcw, TrendingUp, AlertTriangle, CalendarClock, CircleDollarSign, BarChart3 } from 'lucide-vue-next'

interface OwnerFinancePayload {
  kpis: {
    psychologists_total: number
    subscriptions_active: number
    subscriptions_trialing: number
    subscriptions_past_due: number
    subscriptions_canceled: number
    subscriptions_inactive: number
    pending_subscriptions: number
    monthly_run_rate_mrr: number
    annual_run_rate_arr: number
    average_ticket_mrr: number
  }
  plan_breakdown: Array<{
    plan_name: string
    active: number
    trialing: number
    accounts: number
    mrr: number
  }>
  top_plan?: {
    plan_name: string
    active: number
    trialing: number
    accounts: number
    mrr: number
  } | null
  monthly_trend: Array<{
    month_key: string
    month_label: string
    new_subscriptions: number
    new_mrr: number
    cumulative_mrr: number
  }>
  upcoming_renewals: Array<{
    psychologist_id: string
    name: string
    email: string
    plan_name: string
    status: string
    date: string
    days_left: number
    mrr: number
  }>
  trial_expirations: Array<{
    psychologist_id: string
    name: string
    email: string
    plan_name: string
    trial_ends_at: string
    days_left: number
    mrr: number
  }>
  attention_accounts: Array<{
    psychologist_id: string
    name: string
    email: string
    plan_name: string
    status: string
    reason: string
    next_billing_date?: string | null
    trial_ends_at?: string | null
    mrr: number
  }>
  generated_at: string
  window_months: number
  renewal_window_days: number
}

const payload = ref<OwnerFinancePayload | null>(null)
const isLoading = ref(true)
const isRefreshing = ref(false)

const formatCurrency = (value: number) => {
  return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(value || 0)
}

const formatDate = (value?: string | null) => {
  if (!value) return 'Nao informado'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Nao informado'
  return date.toLocaleDateString('pt-BR')
}

const mrrPeak = computed(() => {
  const values = (payload.value?.monthly_trend || []).map((item) => item.new_mrr || 0)
  const max = Math.max(1, ...values)
  return max
})

const fetchOwnerFinance = async (silent = false) => {
  try {
    if (!silent) isLoading.value = true
    isRefreshing.value = true
    payload.value = await api.get('/admin/finance/dashboard', { params: { months: 6 } })
  } catch (error: any) {
    toast.error(error?.message || 'Nao foi possivel carregar o painel financeiro do SaaS.')
  } finally {
    isLoading.value = false
    isRefreshing.value = false
  }
}

onMounted(() => {
  fetchOwnerFinance(false)
})
</script>

<template>
  <div class="flex flex-col gap-6 w-full max-w-6xl mx-auto pb-12">
    <header class="animate-fade-in-up flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
      <div>
        <h2 class="text-3xl font-bold text-slate-800 tracking-tight">Financeiro SaaS</h2>
        <p class="text-slate-500 text-sm mt-1">Indicadores de assinatura, receita recorrente e risco de churn.</p>
      </div>
      <Button variant="outline" class="rounded-full gap-2" :disabled="isRefreshing" @click="fetchOwnerFinance(true)">
        <RefreshCcw :class="['w-4 h-4', isRefreshing ? 'animate-spin' : '']" />
        Atualizar
      </Button>
    </header>

    <Card v-if="isLoading" class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
      <CardContent class="py-16 flex justify-center">
        <Spinner class="w-8 h-8 text-slate-800" />
      </CardContent>
    </Card>

    <template v-else-if="payload">
      <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card class="rounded-[1.6rem] border-none shadow-none neu-card bg-emerald-50/70">
          <CardHeader class="pb-2">
            <CardDescription>MRR estimado</CardDescription>
            <CardTitle class="text-2xl text-emerald-700">{{ formatCurrency(payload.kpis.monthly_run_rate_mrr) }}</CardTitle>
          </CardHeader>
        </Card>
        <Card class="rounded-[1.6rem] border-none shadow-none neu-card bg-cyan-50/70">
          <CardHeader class="pb-2">
            <CardDescription>ARR estimado</CardDescription>
            <CardTitle class="text-2xl text-cyan-700">{{ formatCurrency(payload.kpis.annual_run_rate_arr) }}</CardTitle>
          </CardHeader>
        </Card>
        <Card class="rounded-[1.6rem] border-none shadow-none neu-card bg-amber-50/70">
          <CardHeader class="pb-2">
            <CardDescription>Assinaturas ativas + trial</CardDescription>
            <CardTitle class="text-2xl text-amber-700">{{ payload.kpis.subscriptions_active + payload.kpis.subscriptions_trialing }}</CardTitle>
          </CardHeader>
        </Card>
        <Card class="rounded-[1.6rem] border-none shadow-none neu-card bg-rose-50/70">
          <CardHeader class="pb-2">
            <CardDescription>Pendentes (inactive + past_due)</CardDescription>
            <CardTitle class="text-2xl text-rose-700">{{ payload.kpis.pending_subscriptions }}</CardTitle>
          </CardHeader>
        </Card>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card class="rounded-[1.8rem] border-none shadow-none neu-card bg-paper lg:col-span-2">
          <CardHeader class="pb-3">
            <CardTitle class="text-xl text-slate-800 flex items-center gap-2">
              <BarChart3 class="w-5 h-5 text-slate-500" />
              Evolucao de Novas Assinaturas
            </CardTitle>
            <CardDescription>Janela dos ultimos {{ payload.window_months }} meses.</CardDescription>
          </CardHeader>
          <CardContent>
            <div class="flex items-end gap-3 h-44">
              <div
                v-for="item in payload.monthly_trend"
                :key="item.month_key"
                class="flex-1 flex flex-col items-center gap-2"
              >
                <div class="w-full flex items-end justify-center h-32">
                  <div
                    class="w-6 rounded-t-xl bg-emerald-500/80"
                    :style="{ height: `${Math.max((item.new_mrr / mrrPeak) * 100, item.new_mrr > 0 ? 8 : 2)}%` }"
                  />
                </div>
                <p class="text-[10px] font-black uppercase tracking-wider text-slate-500">{{ item.month_label }}</p>
                <p class="text-[10px] text-slate-500">{{ item.new_subscriptions }} novas</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-[1.8rem] border-none shadow-none neu-card bg-paper">
          <CardHeader class="pb-3">
            <CardTitle class="text-xl text-slate-800 flex items-center gap-2">
              <CircleDollarSign class="w-5 h-5 text-slate-500" />
              Plano de Maior Receita
            </CardTitle>
          </CardHeader>
          <CardContent class="space-y-3">
            <div v-if="payload.top_plan" class="rounded-2xl bg-slate-50 p-4 border border-slate-100">
              <p class="text-sm font-bold text-slate-900">{{ payload.top_plan.plan_name }}</p>
              <p class="text-xs text-slate-500 mt-1">{{ payload.top_plan.accounts }} contas</p>
              <p class="text-xl font-black text-emerald-700 mt-2">{{ formatCurrency(payload.top_plan.mrr) }}</p>
            </div>
            <div v-else class="rounded-2xl bg-slate-50 p-4 border border-slate-100 text-sm text-slate-500">
              Sem dados de assinatura com receita no momento.
            </div>
            <div class="rounded-2xl bg-slate-50 p-4 border border-slate-100">
              <p class="text-[11px] font-black uppercase tracking-wider text-slate-500">Ticket medio mensal</p>
              <p class="text-xl font-black text-slate-900 mt-1">{{ formatCurrency(payload.kpis.average_ticket_mrr) }}</p>
            </div>
          </CardContent>
        </Card>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card class="rounded-[1.8rem] border-none shadow-none neu-card bg-paper">
          <CardHeader class="pb-3">
            <CardTitle class="text-lg text-slate-800 flex items-center gap-2">
              <CalendarClock class="w-4 h-4 text-slate-500" />
              Renovacoes em {{ payload.renewal_window_days }} dias
            </CardTitle>
          </CardHeader>
          <CardContent class="space-y-2">
            <div
              v-for="item in payload.upcoming_renewals.slice(0, 6)"
              :key="`renew-${item.psychologist_id}`"
              class="rounded-2xl border border-slate-100 bg-slate-50 p-3"
            >
              <div class="flex items-center justify-between gap-3">
                <p class="text-sm font-semibold text-slate-900 truncate">{{ item.name }}</p>
                <Badge variant="secondary">{{ item.days_left }}d</Badge>
              </div>
              <p class="text-xs text-slate-500 mt-1">{{ item.plan_name }} • {{ formatDate(item.date) }}</p>
            </div>
            <p v-if="payload.upcoming_renewals.length === 0" class="text-sm text-slate-500">Sem renovacoes proximas.</p>
          </CardContent>
        </Card>

        <Card class="rounded-[1.8rem] border-none shadow-none neu-card bg-paper">
          <CardHeader class="pb-3">
            <CardTitle class="text-lg text-slate-800 flex items-center gap-2">
              <TrendingUp class="w-4 h-4 text-slate-500" />
              Trials Encerrando
            </CardTitle>
          </CardHeader>
          <CardContent class="space-y-2">
            <div
              v-for="item in payload.trial_expirations.slice(0, 6)"
              :key="`trial-${item.psychologist_id}`"
              class="rounded-2xl border border-slate-100 bg-slate-50 p-3"
            >
              <div class="flex items-center justify-between gap-3">
                <p class="text-sm font-semibold text-slate-900 truncate">{{ item.name }}</p>
                <Badge variant="secondary">{{ item.days_left }}d</Badge>
              </div>
              <p class="text-xs text-slate-500 mt-1">{{ item.plan_name }} • {{ formatDate(item.trial_ends_at) }}</p>
            </div>
            <p v-if="payload.trial_expirations.length === 0" class="text-sm text-slate-500">Nenhum trial para vencer.</p>
          </CardContent>
        </Card>
      </div>

      <Card class="rounded-[1.8rem] border-none shadow-none neu-card bg-paper">
        <CardHeader class="pb-3">
          <CardTitle class="text-lg text-slate-800 flex items-center gap-2">
            <AlertTriangle class="w-4 h-4 text-rose-500" />
            Contas em Atencao
          </CardTitle>
          <CardDescription>Past due, inactive, canceled ou com cancelamento ao fim do periodo.</CardDescription>
        </CardHeader>
        <CardContent class="space-y-2">
          <div
            v-for="item in payload.attention_accounts.slice(0, 10)"
            :key="`attention-${item.psychologist_id}`"
            class="rounded-2xl border border-rose-100 bg-rose-50/60 p-3"
          >
            <div class="flex items-center justify-between gap-3">
              <p class="text-sm font-semibold text-slate-900 truncate">{{ item.name }}</p>
              <Badge variant="destructive">{{ item.reason }}</Badge>
            </div>
            <p class="text-xs text-slate-500 mt-1">{{ item.plan_name }} • {{ item.email || 'email nao informado' }}</p>
          </div>
          <p v-if="payload.attention_accounts.length === 0" class="text-sm text-slate-500">Sem contas em atencao.</p>
        </CardContent>
      </Card>
    </template>
  </div>
</template>
