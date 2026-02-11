<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '@/services/api'
import { usePerspective } from '@/composables/usePerspective'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import Badge from '@/components/ui/badge.vue'
import { CreditCard, CalendarClock, Wallet, RefreshCw, UserRoundX } from 'lucide-vue-next'

interface SubscriptionDetails {
  plan_name?: string
  status?: string
  billing_cycle?: string
  amount?: number
  currency?: string
  started_at?: string | null
  next_billing_date?: string | null
  trial_ends_at?: string | null
  cancel_at_period_end?: boolean
  payment_method_brand?: string | null
  payment_method_last4?: string | null
  customer_portal_url?: string | null
}

const { perspective } = usePerspective()

const loading = ref(false)
const subscription = ref<SubscriptionDetails | null>(null)
const loadError = ref<string | null>(null)

const canViewSubscription = computed(() => perspective.value === 'psychologist')

const formatDate = (value?: string | null) => {
  if (!value) return 'Nao informado'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Nao informado'
  return date.toLocaleDateString('pt-BR')
}

const formatCurrency = (value?: number, currency?: string) => {
  const amount = typeof value === 'number' ? value : 0
  return new Intl.NumberFormat('pt-BR', {
    style: 'currency',
    currency: currency || 'BRL'
  }).format(amount)
}

const statusLabel = computed(() => {
  const status = subscription.value?.status ?? 'inactive'
  const map: Record<string, string> = {
    active: 'Ativa',
    trialing: 'Em periodo de teste',
    past_due: 'Pagamento pendente',
    canceled: 'Cancelada',
    inactive: 'Inativa'
  }
  return map[status] ?? 'Inativa'
})

const statusVariant = computed<'default' | 'secondary' | 'destructive'>(() => {
  const status = subscription.value?.status ?? 'inactive'
  if (status === 'active' || status === 'trialing') return 'default'
  if (status === 'past_due') return 'destructive'
  return 'secondary'
})

const billingCycleLabel = computed(() => {
  return subscription.value?.billing_cycle === 'yearly' ? 'Anual' : 'Mensal'
})

const paymentMethodLabel = computed(() => {
  const brand = subscription.value?.payment_method_brand
  const last4 = subscription.value?.payment_method_last4
  if (!brand || !last4) return 'Nao informado'
  return `${brand.toUpperCase()} •••• ${last4}`
})

const fetchSubscription = async () => {
  if (!canViewSubscription.value) return
  try {
    loadError.value = null
    loading.value = true
    subscription.value = await api.get('/psychologists/subscription')
  } catch (error: any) {
    loadError.value = error?.message || 'Nao foi possivel carregar os detalhes da assinatura.'
  } finally {
    loading.value = false
  }
}

onMounted(fetchSubscription)
</script>

<template>
  <div class="flex flex-col gap-6 w-full max-w-5xl mx-auto pb-12">
    <header class="animate-fade-in-up flex flex-col sm:flex-row justify-between items-start sm:items-end gap-4">
      <div>
        <div class="flex items-center gap-2 mb-1">
          <div class="w-9 h-9 rounded-xl bg-slate-900 text-white flex items-center justify-center">
            <CreditCard class="w-5 h-5" />
          </div>
          <h2 class="text-3xl font-bold text-slate-800 tracking-tight">Minha Assinatura</h2>
        </div>
        <p class="text-slate-500 text-sm">Detalhes do seu plano do SaaS PsicoSecretary.</p>
      </div>

      <Button variant="outline" class="rounded-full gap-2" @click="fetchSubscription" :disabled="loading || !canViewSubscription">
        <RefreshCw :class="['w-4 h-4', loading ? 'animate-spin' : '']" />
        Atualizar
      </Button>
    </header>

    <Card v-if="!canViewSubscription" class="rounded-[2rem] border-none shadow-sm bg-white/70">
      <CardHeader class="pb-3">
        <CardTitle class="text-xl text-slate-800 flex items-center gap-2">
          <UserRoundX class="w-5 h-5 text-slate-500" />
          Acesso indisponivel neste perfil
        </CardTitle>
        <CardDescription>
          A assinatura do SaaS fica disponivel apenas no perfil de psicologo.
        </CardDescription>
      </CardHeader>
    </Card>

    <template v-else>
      <Card class="rounded-[2rem] border-none shadow-sm glass overflow-hidden">
        <CardHeader class="pb-4 border-b border-slate-200/30 bg-slate-50/30">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <div>
              <CardTitle class="text-2xl font-bold text-slate-800">{{ subscription?.plan_name || 'Plano nao definido' }}</CardTitle>
              <CardDescription>Assinatura vinculada a sua conta profissional.</CardDescription>
            </div>
            <Badge :variant="statusVariant" class="rounded-full px-3 py-1">
              {{ statusLabel }}
            </Badge>
          </div>
        </CardHeader>
        <CardContent class="p-6 sm:p-8">
          <p v-if="loadError" class="text-sm text-red-600 mb-5">{{ loadError }}</p>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div class="rounded-2xl border border-slate-200/80 bg-white p-4">
              <p class="text-xs font-bold uppercase tracking-wider text-slate-500">Valor</p>
              <p class="text-lg font-bold text-slate-900 mt-1">{{ formatCurrency(subscription?.amount, subscription?.currency) }}</p>
              <p class="text-xs text-slate-500 mt-1">Ciclo {{ billingCycleLabel }}</p>
            </div>

            <div class="rounded-2xl border border-slate-200/80 bg-white p-4">
              <p class="text-xs font-bold uppercase tracking-wider text-slate-500">Forma de pagamento</p>
              <p class="text-lg font-bold text-slate-900 mt-1">{{ paymentMethodLabel }}</p>
              <p class="text-xs text-slate-500 mt-1">Cartao cadastrado</p>
            </div>

            <div class="rounded-2xl border border-slate-200/80 bg-white p-4 flex items-start gap-3">
              <CalendarClock class="w-5 h-5 text-slate-500 mt-0.5 shrink-0" />
              <div>
                <p class="text-xs font-bold uppercase tracking-wider text-slate-500">Proxima cobranca</p>
                <p class="text-base font-bold text-slate-900 mt-1">{{ formatDate(subscription?.next_billing_date) }}</p>
              </div>
            </div>

            <div class="rounded-2xl border border-slate-200/80 bg-white p-4 flex items-start gap-3">
              <Wallet class="w-5 h-5 text-slate-500 mt-0.5 shrink-0" />
              <div>
                <p class="text-xs font-bold uppercase tracking-wider text-slate-500">Renovacao automatica</p>
                <p class="text-base font-bold text-slate-900 mt-1">
                  {{ subscription?.cancel_at_period_end ? 'Desativada ao fim do ciclo' : 'Ativada' }}
                </p>
              </div>
            </div>
          </div>

          <div class="mt-6 p-4 rounded-2xl bg-slate-50 border border-slate-200/80 text-sm text-slate-600">
            <p>
              Inicio do plano: <strong>{{ formatDate(subscription?.started_at) }}</strong>
              <span v-if="subscription?.trial_ends_at">
                • Fim do periodo de teste: <strong>{{ formatDate(subscription?.trial_ends_at) }}</strong>
              </span>
            </p>
          </div>

          <div class="mt-6">
            <a
              v-if="subscription?.customer_portal_url"
              :href="subscription.customer_portal_url"
              target="_blank"
              rel="noopener noreferrer"
            >
              <Button class="rounded-full px-6">Gerenciar assinatura</Button>
            </a>
            <p v-else class="text-xs text-slate-500">
              O portal de gestao da assinatura ainda nao esta configurado para a sua conta.
            </p>
          </div>
        </CardContent>
      </Card>
    </template>
  </div>
</template>
