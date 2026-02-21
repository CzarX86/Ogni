<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '@/services/api'
import { usePerspective } from '@/composables/usePerspective'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Badge from '@/components/ui/badge.vue'
import { CreditCard, CalendarClock, Wallet, RefreshCw, UserRoundX } from 'lucide-vue-next'
import { useFeatureAccess, type FeatureAccessResult } from '@/composables/useFeatureAccess'

interface SubscriptionDetails {
  plan_name?: string
  platform_plan_code?: string | null
  status?: string
  billing_cycle?: string
  amount?: number
  currency?: string
  payment_mode?: string
  payment_fee_included?: boolean
  checkout_fee_percent?: number
  included_tokens_monthly?: number
  token_overage_unit_price?: number
  accountant_payout_fee_percent?: number
  ai_feature_prices?: Record<string, number>
  started_at?: string | null
  next_billing_date?: string | null
  trial_ends_at?: string | null
  cancel_at_period_end?: boolean
  payment_method_brand?: string | null
  payment_method_last4?: string | null
  customer_portal_url?: string | null
}

interface MockTransaction {
  id: string
  status: string
  amount: number
  net_amount?: number
  platform_fee_amount?: number
  created_at?: string
}

interface BillingCatalogPayload {
  plans: Record<string, {
    plan_code: string
    plan_name: string
    subscription_amount: number
    checkout_fee_percent: number
    payment_fee_included: boolean
    included_tokens_monthly: number
    token_overage_unit_price: number
    accountant_payout_fee_percent: number
    ai_feature_prices: Record<string, number>
  }>
}

const { perspective } = usePerspective()

const loading = ref(false)
const isPaying = ref(false)
const isSettingPlan = ref(false)
const isChargingOverage = ref(false)
const isChargingAIFeature = ref(false)
const isPayingAccountant = ref(false)
const subscription = ref<SubscriptionDetails | null>(null)
const loadError = ref<string | null>(null)
const paymentFeedback = ref<string | null>(null)
const lastTransaction = ref<MockTransaction | null>(null)
const billingCatalog = ref<BillingCatalogPayload | null>(null)
const selectedPlanCode = ref('pro')
const tokenUsage = ref<number>(200000)
const selectedAIFeature = ref('advanced_summary')
const aiFeatureQuantity = ref<number>(1)
const accountantId = ref('accountant-demo')
const accountantAmount = ref<number>(350)

const canViewSubscription = computed(() => perspective.value === 'psychologist')

const aiFeatureOptions = computed(() => {
  const prices = subscription.value?.ai_feature_prices || {}
  const entries = Object.entries(prices)
  if (entries.length === 0) {
    return [{ code: 'advanced_summary', price: 0 }]
  }
  return entries.map(([code, price]) => ({ code, price: Number(price || 0) }))
})

const { resolveAccess: resolveFeatureAccess } = useFeatureAccess()
const tokenOverageAccess = ref<FeatureAccessResult | null>(null)
const aiFeatureAccess = ref<FeatureAccessResult | null>(null)

const syncSubscriptionDerivedState = () => {
  selectedPlanCode.value = String(subscription.value?.platform_plan_code || 'pro')
  const firstFeature = Object.keys(subscription.value?.ai_feature_prices || {})[0]
  if (firstFeature) {
    selectedAIFeature.value = firstFeature
  }
  if (typeof subscription.value?.included_tokens_monthly === 'number') {
    tokenUsage.value = Math.max(subscription.value.included_tokens_monthly + 25000, 0)
  }
}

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

watch(selectedAIFeature, async (val) => {
  aiFeatureAccess.value = await resolveFeatureAccess(val)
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
    syncSubscriptionDerivedState()
  } catch (error: any) {
    loadError.value = error?.message || 'Nao foi possivel carregar os detalhes da assinatura.'
  } finally {
    loading.value = false
  }
}

const fetchBillingCatalog = async () => {
  try {
    const payload = await api.get('/finance/mock/billing-catalog')
    billingCatalog.value = payload
  } catch {
    billingCatalog.value = null
  }
}

const paySubscriptionMock = async () => {
  if (!canViewSubscription.value) return
  try {
    paymentFeedback.value = null
    isPaying.value = true
    const response = await api.post('/finance/mock/subscription/pay', {})
    if (response?.subscription) {
      subscription.value = response.subscription
      syncSubscriptionDerivedState()
    } else {
      await fetchSubscription()
    }
    if (response?.transaction) {
      lastTransaction.value = response.transaction
    }
    paymentFeedback.value = response?.notice || response?.message || 'Pagamento simulado com sucesso.'
  } catch (error: any) {
    paymentFeedback.value = error?.message || 'Nao foi possivel simular o pagamento da assinatura.'
  } finally {
    isPaying.value = false
  }
}

const setPlanMock = async () => {
  if (!canViewSubscription.value) return
  try {
    paymentFeedback.value = null
    isSettingPlan.value = true
    const response = await api.post('/finance/mock/subscription/set-plan', {
      plan_code: selectedPlanCode.value,
    })
    if (response?.subscription) {
      subscription.value = response.subscription
      syncSubscriptionDerivedState()
    } else {
      await fetchSubscription()
    }
    paymentFeedback.value = response?.notice || response?.message || 'Plano atualizado em modo teste.'
  } catch (error: any) {
    paymentFeedback.value = error?.message || 'Nao foi possivel atualizar o plano mock.'
  } finally {
    isSettingPlan.value = false
  }
}

const chargeTokenOverageMock = async () => {
  if (!canViewSubscription.value) return
  try {
    paymentFeedback.value = null
    isChargingOverage.value = true
    const response = await api.post('/finance/mock/token-overage/charge', {
      used_tokens: tokenUsage.value,
    })
    if (response?.transaction) {
      lastTransaction.value = response.transaction
    }
    paymentFeedback.value = response?.notice || response?.message || 'Excedente de tokens simulado.'
  } catch (error: any) {
    paymentFeedback.value = error?.message || 'Nao foi possivel simular excedente de tokens.'
  } finally {
    isChargingOverage.value = false
  }
}

const chargeAIFeatureMock = async () => {
  if (!canViewSubscription.value) return
  try {
    paymentFeedback.value = null
    isChargingAIFeature.value = true
    const response = await api.post('/finance/mock/ai-feature/charge', {
      feature_code: selectedAIFeature.value,
      quantity: aiFeatureQuantity.value,
    })
    if (response?.transaction) {
      lastTransaction.value = response.transaction
    }
    paymentFeedback.value = response?.notice || response?.message || 'Cobranca de IA avancada simulada.'
  } catch (error: any) {
    paymentFeedback.value = error?.message || 'Nao foi possivel simular a cobranca de IA.'
  } finally {
    isChargingAIFeature.value = false
  }
}

const payAccountantMock = async () => {
  if (!canViewSubscription.value) return
  try {
    paymentFeedback.value = null
    isPayingAccountant.value = true
    const response = await api.post('/finance/mock/accountant/pay', {
      accountant_id: accountantId.value,
      amount: accountantAmount.value,
    })
    if (response?.transaction) {
      lastTransaction.value = response.transaction
    }
    paymentFeedback.value = response?.notice || response?.message || 'Pagamento ao contador simulado.'
  } catch (error: any) {
    paymentFeedback.value = error?.message || 'Nao foi possivel simular pagamento ao contador.'
  } finally {
    isPayingAccountant.value = false
  }
}

onMounted(async () => {
  await Promise.all([fetchSubscription(), fetchBillingCatalog()])
  tokenOverageAccess.value = await resolveFeatureAccess('token_overage')
  aiFeatureAccess.value = await resolveFeatureAccess(selectedAIFeature.value)
})
</script>

<template>
  <div class="app-page">
    <header class="animate-fade-in-up flex flex-col sm:flex-row justify-between items-start sm:items-end gap-4">
      <div>
        <div class="flex items-center gap-2 mb-1">
          <div class="w-9 h-9 rounded-xl bg-slate-900 text-white flex items-center justify-center">
            <CreditCard class="w-5 h-5" />
          </div>
          <h2 class="app-title">Minha Assinatura</h2>
        </div>
        <p class="app-subtitle mt-0">Detalhes do seu plano do SaaS PsicoSecretary.</p>
      </div>

      <Button variant="outline" class="rounded-full gap-2" @click="fetchSubscription" :disabled="loading || !canViewSubscription">
        <RefreshCw :class="['w-4 h-4', loading ? 'animate-spin' : '']" />
        Atualizar
      </Button>
    </header>

    <Card v-if="!canViewSubscription" class="app-card-soft bg-white/70">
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
      <Card class="app-card-soft">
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
        <CardContent class="app-card-body">
          <p v-if="loadError" class="text-sm text-red-600 mb-5">{{ loadError }}</p>
          <p v-if="paymentFeedback" class="text-sm text-emerald-700 mb-5">{{ paymentFeedback }}</p>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div class="rounded-2xl border border-slate-200/80 bg-white p-4">
              <p class="text-xs font-bold uppercase tracking-wider text-slate-500">Valor</p>
              <p class="text-lg font-bold text-slate-900 mt-1">{{ formatCurrency(subscription?.amount, subscription?.currency) }}</p>
              <p class="text-xs text-slate-500 mt-1">Ciclo {{ billingCycleLabel }}</p>
            </div>

            <div class="rounded-2xl border border-slate-200/80 bg-white p-4">
              <p class="text-xs font-bold uppercase tracking-wider text-slate-500">Forma de pagamento</p>
              <p class="text-lg font-bold text-slate-900 mt-1">{{ paymentMethodLabel }}</p>
              <p class="text-xs text-slate-500 mt-1">
                {{ subscription?.payment_mode === 'mock' ? 'Ambiente de testes (sem cartao)' : 'Cartao cadastrado' }}
              </p>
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
            <p class="mt-2 text-xs">
              Taxa do checkout paciente->psicologo:
              <strong>
                {{ subscription?.payment_fee_included ? 'embutida no pacote' : `${subscription?.checkout_fee_percent ?? 0}%` }}
              </strong>
            </p>
          </div>

          <div class="mt-6 grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div class="rounded-2xl border border-slate-200/80 bg-white p-4 space-y-3">
              <p class="text-xs font-bold uppercase tracking-wider text-slate-500">Pacote atual</p>
              <div class="grid grid-cols-1 sm:grid-cols-[1fr_auto] gap-3 items-end">
                <div class="space-y-2">
                  <Label class="text-xs text-slate-500">Plano</Label>
                  <Select v-model="selectedPlanCode">
                    <SelectTrigger class="rounded-xl bg-white">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem
                        v-for="plan in Object.values(billingCatalog?.plans || {})"
                        :key="plan.plan_code"
                        :value="plan.plan_code"
                      >
                        {{ plan.plan_name }} ({{ plan.plan_code }})
                      </SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <Button class="rounded-full bg-slate-900 text-white" :disabled="isSettingPlan" @click="setPlanMock">
                  <RefreshCw :class="['w-4 h-4 mr-2', isSettingPlan ? 'animate-spin' : '']" />
                  Aplicar plano
                </Button>
              </div>
              <p class="text-xs text-slate-500">
                Tokens inclusos: <strong>{{ subscription?.included_tokens_monthly ?? 0 }}</strong> •
                Excedente/token: <strong>{{ formatCurrency(subscription?.token_overage_unit_price || 0) }}</strong> •
                Fee repasse contador: <strong>{{ subscription?.accountant_payout_fee_percent ?? 0 }}%</strong>
              </p>
            </div>

            <div class="rounded-2xl border border-slate-200/80 bg-white p-4 space-y-3">
              <p class="text-xs font-bold uppercase tracking-wider text-slate-500">Cobrancas mock</p>
              <div class="grid grid-cols-1 sm:grid-cols-[1fr_auto] gap-3 items-end">
                <div class="space-y-1.5">
                  <Label class="text-xs text-slate-500">Uso total de tokens no mes</Label>
                  <Input v-model.number="tokenUsage" type="number" min="0" class="rounded-xl bg-white" />
                </div>
                <Button
                  class="rounded-full bg-slate-900 text-white"
                  :disabled="isChargingOverage || tokenOverageAccess?.allowed === false"
                  @click="chargeTokenOverageMock"
                >
                  <RefreshCw :class="['w-4 h-4 mr-2', isChargingOverage ? 'animate-spin' : '']" />
                  Cobrar excedente
                </Button>
              </div>
              <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 items-end">
                <div class="space-y-1.5 sm:col-span-2">
                  <Label class="text-xs text-slate-500">Feature IA avancada</Label>
                  <Select v-model="selectedAIFeature">
                    <SelectTrigger class="rounded-xl bg-white">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem v-for="item in aiFeatureOptions" :key="item.code" :value="item.code">
                        {{ item.code }} ({{ formatCurrency(item.price) }})
                      </SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div class="space-y-1.5">
                  <Label class="text-xs text-slate-500">Qtd</Label>
                  <Input v-model.number="aiFeatureQuantity" type="number" min="1" step="1" class="rounded-xl bg-white" />
                </div>
              </div>
              <Button
                class="rounded-full bg-slate-900 text-white"
                :disabled="isChargingAIFeature || aiFeatureAccess?.allowed === false"
                @click="chargeAIFeatureMock"
              >
                <RefreshCw :class="['w-4 h-4 mr-2', isChargingAIFeature ? 'animate-spin' : '']" />
                Cobrar IA avancada
              </Button>
              <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 items-end">
                <div class="space-y-1.5">
                  <Label class="text-xs text-slate-500">ID do contador</Label>
                  <Input v-model="accountantId" class="rounded-xl bg-white" />
                </div>
                <div class="space-y-1.5">
                  <Label class="text-xs text-slate-500">Valor</Label>
                  <Input v-model.number="accountantAmount" type="number" min="0" step="0.01" class="rounded-xl bg-white" />
                </div>
                <Button class="rounded-full bg-slate-900 text-white" :disabled="isPayingAccountant" @click="payAccountantMock">
                  <RefreshCw :class="['w-4 h-4 mr-2', isPayingAccountant ? 'animate-spin' : '']" />
                  Pagar contador
                </Button>
              </div>
            </div>
          </div>

          <div class="mt-6">
            <Button
              class="rounded-full px-6 bg-slate-900 text-white mr-2"
              :disabled="isPaying"
              @click="paySubscriptionMock"
            >
              <RefreshCw :class="['w-4 h-4 mr-2', isPaying ? 'animate-spin' : '']" />
              Pagar agora (teste)
            </Button>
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

          <div v-if="lastTransaction" class="mt-6 rounded-2xl border border-emerald-100 bg-emerald-50/60 p-4">
            <p class="text-xs font-bold uppercase tracking-wider text-emerald-700">Ultima transacao mock</p>
            <p class="text-sm text-slate-800 mt-1">
              {{ lastTransaction.id }} • {{ lastTransaction.status }}
            </p>
            <p class="text-xs text-slate-600 mt-1">
              Bruto: {{ formatCurrency(lastTransaction.amount, subscription?.currency) }} •
              Fee plataforma: {{ formatCurrency(lastTransaction.platform_fee_amount || 0, subscription?.currency) }} •
              Liquido: {{ formatCurrency(lastTransaction.net_amount || 0, subscription?.currency) }}
            </p>
          </div>
        </CardContent>
      </Card>
    </template>
  </div>
</template>
