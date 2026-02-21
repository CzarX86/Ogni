<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import Badge from '@/components/ui/badge.vue'
import { RefreshCcw, CalendarClock, Save, Plus, Pencil, Trash2, History } from 'lucide-vue-next'

interface BillingPlan {
  plan_code: string
  plan_name: string
  subscription_amount: number
  billing_cycle: string
  currency: string
  payment_mode: string
  payment_fee_included: boolean
  checkout_fee_percent: number
  included_tokens_monthly: number
  token_overage_unit_price: number
  accountant_payout_fee_percent: number
  ai_feature_prices: Record<string, number>
  source?: string
  id?: string
  effective_from?: string
  effective_from_brt?: string
  effective_tz?: string
  features_enabled?: string[]
  feature_limits?: Record<string, number | null>
  note?: string | null
}

interface BillingVersion extends BillingPlan {
  id: string
  effective_from: string
  timeline_status: 'scheduled' | 'active' | 'historical'
  is_locked: boolean
  note?: string | null
  created_at?: string | null
  updated_at?: string | null
  created_by?: string | null
  updated_by?: string | null
}

interface BillingMatrixResponse {
  default_plan_code: string
  as_of: string
  plans: Record<string, BillingPlan>
  versions: BillingVersion[]
}

interface AuditEntry {
  id: string
  action: string
  doc_id: string
  user_id?: string
  timestamp?: string
}

const loading = ref(false)
const saving = ref(false)
const resolving = ref(false)
const deletingId = ref<string | null>(null)
const matrix = ref<BillingMatrixResponse | null>(null)
const auditEntries = ref<AuditEntry[]>([])
const selectedPlanFilter = ref('__all')
const featureListInput = ref('advanced_summary,diagnostic_support,voice_insights,token_overage,ai_playground,accountant_payout')
const featureLimitsInput = ref('')
const grants = ref<any[]>([])
const grantUserId = ref('')
const grantTenantId = ref('')
const grantFeatureCode = ref('')
const grantType = ref<'allow' | 'limit'>('allow')
const grantLimitValue = ref<number | null>(null)
const grantExpiresAt = ref('')

const editingVersionId = ref<string | null>(null)
const formPlanCode = ref('pro')
const formPlanName = ref('Pro')
const formEffectiveFromLocal = ref('')
const formSubscriptionAmount = ref<number>(149.9)
const formBillingCycle = ref('monthly')
const formCurrency = ref('BRL')
const formPaymentMode = ref('mock')
const formPaymentFeeIncluded = ref(false)
const formCheckoutFeePercent = ref<number>(0)
const formIncludedTokensMonthly = ref<number>(0)
const formTokenOverageUnitPrice = ref<number>(0)
const formAccountantPayoutFeePercent = ref<number>(0)
const formAiFeaturePricesJson = ref('{}')
const formNote = ref('')

const resolvePlanCode = ref('pro')
const resolveAtLocal = ref('')
const resolvedPlan = ref<BillingPlan | null>(null)

const normalizePathParam = (value: string) => {
  const normalized = String(value || '').trim().toLowerCase()
  return normalized || ''
}

const toDatetimeLocal = (isoValue?: string | null) => {
  if (!isoValue) return ''
  const date = new Date(isoValue)
  if (Number.isNaN(date.getTime())) return ''
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  return `${year}-${month}-${day}T${hours}:${minutes}`
}

const fromDatetimeLocal = (value: string) => {
  const raw = String(value || '').trim()
  if (!raw) return null
  const parsed = new Date(raw)
  if (Number.isNaN(parsed.getTime())) return null
  return parsed.toISOString()
}

const formatDateTime = (isoValue?: string | null) => {
  if (!isoValue) return '-'
  const date = new Date(isoValue)
  if (Number.isNaN(date.getTime())) return '-'
  return date.toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

const formatCurrency = (value?: number, currency = 'BRL') => {
  const amount = Number.isFinite(value) ? Number(value) : 0
  return amount.toLocaleString('pt-BR', { style: 'currency', currency })
}

const knownPlanCodes = computed(() => {
  const set = new Set<string>()
  Object.keys(matrix.value?.plans || {}).forEach((code) => set.add(code))
  ;(matrix.value?.versions || []).forEach((item) => set.add(item.plan_code))
  return Array.from(set).sort((a, b) => a.localeCompare(b))
})

const filteredVersions = computed(() => {
  const all = matrix.value?.versions || []
  if (selectedPlanFilter.value === '__all') return all
  return all.filter((item) => item.plan_code === selectedPlanFilter.value)
})

const applyFormFromPlan = (planCode: string) => {
  const normalized = normalizePathParam(planCode)
  const plan = (matrix.value?.plans || {})[normalized]
  const base = plan || {
    plan_code: normalized || 'pro',
    plan_name: normalized ? normalized.toUpperCase() : 'Plano',
    subscription_amount: 0,
    billing_cycle: 'monthly',
    currency: 'BRL',
    payment_mode: 'mock',
    payment_fee_included: false,
    checkout_fee_percent: 0,
    included_tokens_monthly: 0,
    token_overage_unit_price: 0,
    accountant_payout_fee_percent: 0,
    ai_feature_prices: {},
  }

  formPlanCode.value = base.plan_code || normalized || 'pro'
  formPlanName.value = base.plan_name || 'Plano'
  formSubscriptionAmount.value = Number(base.subscription_amount || 0)
  formBillingCycle.value = String(base.billing_cycle || 'monthly')
  formCurrency.value = String(base.currency || 'BRL')
  formPaymentMode.value = String(base.payment_mode || 'mock')
  formPaymentFeeIncluded.value = Boolean(base.payment_fee_included)
  formCheckoutFeePercent.value = Number(base.checkout_fee_percent || 0)
  formIncludedTokensMonthly.value = Number(base.included_tokens_monthly || 0)
  formTokenOverageUnitPrice.value = Number(base.token_overage_unit_price || 0)
  formAccountantPayoutFeePercent.value = Number(base.accountant_payout_fee_percent || 0)
  formAiFeaturePricesJson.value = JSON.stringify(base.ai_feature_prices || {}, null, 2)
  formNote.value = ''
  featureListInput.value = (base.features_enabled || []).join(', ')
  featureLimitsInput.value = Object.entries(base.feature_limits || {})
    .map(([code, val]) => (val === null || val === undefined ? `${code}:` : `${code}:${val}`))
    .join('\n')

  const tomorrow = new Date(Date.now() + 24 * 60 * 60 * 1000)
  formEffectiveFromLocal.value = toDatetimeLocal(tomorrow.toISOString())
  editingVersionId.value = null
}

const applyFormFromVersion = (version: BillingVersion) => {
  editingVersionId.value = version.id
  formPlanCode.value = version.plan_code
  formPlanName.value = version.plan_name
  formEffectiveFromLocal.value = toDatetimeLocal(version.effective_from)
  formSubscriptionAmount.value = Number(version.subscription_amount || 0)
  formBillingCycle.value = String(version.billing_cycle || 'monthly')
  formCurrency.value = String(version.currency || 'BRL')
  formPaymentMode.value = String(version.payment_mode || 'mock')
  formPaymentFeeIncluded.value = Boolean(version.payment_fee_included)
  formCheckoutFeePercent.value = Number(version.checkout_fee_percent || 0)
  formIncludedTokensMonthly.value = Number(version.included_tokens_monthly || 0)
  formTokenOverageUnitPrice.value = Number(version.token_overage_unit_price || 0)
  formAccountantPayoutFeePercent.value = Number(version.accountant_payout_fee_percent || 0)
  formAiFeaturePricesJson.value = JSON.stringify(version.ai_feature_prices || {}, null, 2)
  formNote.value = version.note || ''
  featureListInput.value = (version.features_enabled || []).join(', ')
  featureLimitsInput.value = Object.entries(version.feature_limits || {})
    .map(([code, val]) => (val === null || val === undefined ? `${code}:` : `${code}:${val}`))
    .join('\n')
}

const loadMatrix = async () => {
  try {
    loading.value = true
    const params: Record<string, string> = {}
    if (selectedPlanFilter.value !== '__all') {
      params.plan_code = selectedPlanFilter.value
    }
    matrix.value = await api.get('/admin/billing-matrix', { params })

    if (!formPlanCode.value) {
      applyFormFromPlan(matrix.value?.default_plan_code || 'pro')
    }

    if (!resolvePlanCode.value) {
      resolvePlanCode.value = matrix.value?.default_plan_code || 'pro'
    }
  } catch (error: any) {
    console.error('Failed to load billing matrix', error)
    toast.error(error?.message || 'Falha ao carregar matriz de pacotes.')
  } finally {
    loading.value = false
  }
}

const loadAudit = async () => {
  try {
    const payload = await api.get('/admin/billing-matrix/audit', { params: { limit: 30 } })
    auditEntries.value = payload?.items || []
  } catch {
    auditEntries.value = []
  }
}

const createGrant = async () => {
  if (!grantUserId.value.trim() || !grantTenantId.value.trim() || !grantFeatureCode.value.trim()) {
    toast.error('Informe user_id, tenant_id e feature_code.')
    return
  }
  try {
    const payload: any = {
      user_id: grantUserId.value.trim(),
      tenant_id: grantTenantId.value.trim(),
      feature_code: grantFeatureCode.value.trim(),
      grant_type: grantType.value,
    }
    if (grantLimitValue.value !== null && grantLimitValue.value !== undefined) payload.limit_value = grantLimitValue.value
    if (grantExpiresAt.value) payload.expires_at = grantExpiresAt.value
    await api.post('/admin/feature-grants', payload)
    toast.success('Grant criado.')
    grantFeatureCode.value = ''
    grantLimitValue.value = null
    grantExpiresAt.value = ''
    await loadGrants()
  } catch (error: any) {
    toast.error(error?.message || 'Falha ao criar grant.')
  }
}

const deleteGrant = async (grantId: string) => {
  if (!grantId) return
  try {
    await api.delete(`/admin/feature-grants/${grantId}`)
    toast.success('Grant removido.')
    await loadGrants()
  } catch (error: any) {
    toast.error(error?.message || 'Falha ao remover grant.')
  }
}

const loadGrants = async () => {
  try {
    const payload = await api.get('/admin/feature-grants')
    grants.value = payload?.items || []
  } catch (error: any) {
    console.error('Failed to load grants', error)
    grants.value = []
  }
}

const parseAiFeaturePrices = () => {
  try {
    const raw = JSON.parse(formAiFeaturePricesJson.value || '{}')
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
      throw new Error('JSON inválido para ai_feature_prices.')
    }
    const normalized: Record<string, number> = {}
    for (const [key, value] of Object.entries(raw)) {
      const code = String(key || '').trim()
      if (!code) continue
      const amount = Number(value)
      if (!Number.isFinite(amount) || amount < 0) {
        throw new Error(`Valor inválido para ${code}.`)
      }
      normalized[code] = amount
    }
    return normalized
  } catch (error: any) {
    throw new Error(error?.message || 'Não foi possível interpretar ai_feature_prices.')
  }
}

const parseFeatureList = () => {
  return featureListInput.value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
}

const parseFeatureLimits = () => {
  const limits: Record<string, number | null> = {}
  const rows = featureLimitsInput.value
    .split('\n')
    .map((row) => row.trim())
    .filter(Boolean)
  for (const row of rows) {
    const [codeRaw, valueRaw] = row.split(':').map((p) => p.trim())
    if (!codeRaw) continue
    if (!valueRaw) {
      limits[codeRaw] = null
      continue
    }
    const num = Number(valueRaw)
    if (!Number.isFinite(num) || num < 0) continue
    limits[codeRaw] = num
  }
  return limits
}

const saveVersion = async () => {
  const effectiveFrom = fromDatetimeLocal(formEffectiveFromLocal.value)
  if (!effectiveFrom) {
    toast.error('Informe uma data/hora de vigência válida.')
    return
  }

  const planCode = normalizePathParam(formPlanCode.value)
  if (!planCode) {
    toast.error('Informe um plan_code válido.')
    return
  }

  let aiFeaturePrices: Record<string, number>
  try {
    aiFeaturePrices = parseAiFeaturePrices()
  } catch (error: any) {
    toast.error(error?.message || 'ai_feature_prices inválido.')
    return
  }

  const payload = {
    plan_code: planCode,
    plan_name: formPlanName.value,
    effective_from: effectiveFrom,
    subscription_amount: Number(formSubscriptionAmount.value || 0),
    billing_cycle: formBillingCycle.value,
    currency: formCurrency.value,
    payment_mode: formPaymentMode.value,
    payment_fee_included: formPaymentFeeIncluded.value,
    checkout_fee_percent: Number(formCheckoutFeePercent.value || 0),
    included_tokens_monthly: Number(formIncludedTokensMonthly.value || 0),
    token_overage_unit_price: Number(formTokenOverageUnitPrice.value || 0),
    accountant_payout_fee_percent: Number(formAccountantPayoutFeePercent.value || 0),
    ai_feature_prices: aiFeaturePrices,
    features_enabled: parseFeatureList(),
    feature_limits: parseFeatureLimits(),
    note: formNote.value || null,
  }

  try {
    saving.value = true
    if (editingVersionId.value) {
      await api.put(`/admin/billing-matrix/${editingVersionId.value}`, payload)
      toast.success('Versão atualizada com sucesso.')
    } else {
      await api.post('/admin/billing-matrix', payload)
      toast.success('Versão criada com sucesso.')
    }

    await Promise.all([loadMatrix(), loadAudit()])
    applyFormFromPlan(planCode)
  } catch (error: any) {
    console.error('Failed to save billing matrix version', error)
    toast.error(error?.message || 'Falha ao salvar versão da matriz.')
  } finally {
    saving.value = false
  }
}

const removeVersion = async (version: BillingVersion) => {
  if (!window.confirm(`Remover a versão ${version.id} (${version.plan_code})?`)) {
    return
  }

  try {
    deletingId.value = version.id
    await api.delete(`/admin/billing-matrix/${version.id}`)
    toast.success('Versão futura removida.')
    await Promise.all([loadMatrix(), loadAudit()])
  } catch (error: any) {
    console.error('Failed to delete billing matrix version', error)
    toast.error(error?.message || 'Falha ao remover versão.')
  } finally {
    deletingId.value = null
  }
}

const runResolve = async () => {
  const code = normalizePathParam(resolvePlanCode.value)
  if (!code) {
    toast.error('Selecione um plano para simular.')
    return
  }

  const at = fromDatetimeLocal(resolveAtLocal.value)
  if (!at) {
    toast.error('Informe uma data/hora válida para simulação.')
    return
  }

  try {
    resolving.value = true
    const payload = await api.get('/admin/billing-matrix/resolve', {
      params: {
        plan_code: code,
        at,
      },
    })
    resolvedPlan.value = payload?.plan || null
  } catch (error: any) {
    console.error('Failed to resolve billing matrix', error)
    toast.error(error?.message || 'Falha ao resolver preço por vigência.')
  } finally {
    resolving.value = false
  }
}

onMounted(async () => {
  const tomorrow = new Date(Date.now() + 24 * 60 * 60 * 1000)
  formEffectiveFromLocal.value = toDatetimeLocal(tomorrow.toISOString())
  resolveAtLocal.value = toDatetimeLocal(new Date().toISOString())

  await Promise.all([loadMatrix(), loadAudit(), loadGrants()])
  if (matrix.value?.default_plan_code) {
    applyFormFromPlan(matrix.value.default_plan_code)
    resolvePlanCode.value = matrix.value.default_plan_code
  }
})
</script>

<template>
  <main class="flex-1 flex flex-col gap-6 w-full">
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div>
        <h2 class="text-3xl font-bold text-slate-900 tracking-tight">Matriz de Pacotes</h2>
        <p class="text-slate-500 text-sm mt-1">
          Controle de preços versionado por vigência, sem alteração retroativa.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <Button
          variant="outline"
          class="rounded-full"
          :disabled="loading"
          @click="loadMatrix"
        >
          <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': loading }" />
          Atualizar
        </Button>
      </div>
    </header>

    <section class="grid grid-cols-1 xl:grid-cols-3 gap-6">
      <Card class="xl:col-span-2 rounded-3xl border-none shadow-sm">
        <CardHeader>
          <CardTitle class="text-xl flex items-center gap-2">
            <CalendarClock class="w-5 h-5" />
            {{ editingVersionId ? 'Editar versão futura' : 'Nova versão futura' }}
          </CardTitle>
          <CardDescription>
            Cada alteração gera uma nova regra com data de vigência para preservar histórico.
          </CardDescription>
        </CardHeader>
        <CardContent class="space-y-4">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div class="space-y-2">
              <Label>Plan code</Label>
              <Input v-model="formPlanCode" class="rounded-xl" placeholder="ex.: pro" />
            </div>

            <div class="space-y-2">
              <Label>Nome do plano</Label>
              <Input v-model="formPlanName" class="rounded-xl" placeholder="ex.: Pro" />
            </div>

            <div class="space-y-2">
              <Label>Vigência (effective_from)</Label>
              <Input v-model="formEffectiveFromLocal" type="datetime-local" class="rounded-xl" />
            </div>

            <div class="space-y-2">
              <Label>Assinatura mensal/anual (R$)</Label>
              <Input v-model.number="formSubscriptionAmount" type="number" min="0" step="0.01" class="rounded-xl" />
            </div>

            <div class="space-y-2">
              <Label>Ciclo</Label>
              <select v-model="formBillingCycle" class="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm">
                <option value="monthly">monthly</option>
                <option value="yearly">yearly</option>
              </select>
            </div>

            <div class="space-y-2">
              <Label>Moeda</Label>
              <Input v-model="formCurrency" class="rounded-xl" placeholder="BRL" />
            </div>

            <div class="space-y-2">
              <Label>Modo de pagamento</Label>
              <Input v-model="formPaymentMode" class="rounded-xl" placeholder="mock" />
            </div>

            <div class="space-y-2">
              <Label>Checkout fee (%)</Label>
              <Input v-model.number="formCheckoutFeePercent" type="number" min="0" max="100" step="0.01" class="rounded-xl" />
            </div>

            <div class="space-y-2">
              <Label>Tokens incluídos / mês</Label>
              <Input v-model.number="formIncludedTokensMonthly" type="number" min="0" step="1" class="rounded-xl" />
            </div>

            <div class="space-y-2">
              <Label>Preço excedente token</Label>
              <Input v-model.number="formTokenOverageUnitPrice" type="number" min="0" step="0.000001" class="rounded-xl" />
            </div>

            <div class="space-y-2">
              <Label>Fee repasse contador (%)</Label>
              <Input v-model.number="formAccountantPayoutFeePercent" type="number" min="0" max="100" step="0.01" class="rounded-xl" />
            </div>

            <div class="space-y-2">
              <Label>Fee incluso no pacote?</Label>
              <select v-model="formPaymentFeeIncluded" class="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm">
                <option :value="false">Não</option>
                <option :value="true">Sim</option>
              </select>
            </div>
          </div>

          <div class="space-y-2">
            <Label>Preços de funcionalidades IA (JSON)</Label>
            <textarea
              v-model="formAiFeaturePricesJson"
              class="w-full min-h-32 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800 font-mono"
              placeholder='{"advanced_summary": 6.90, "diagnostic_support": 11.90}'
            />
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div class="space-y-2">
              <Label>Features habilitadas (separe por vírgula)</Label>
              <textarea
                v-model="featureListInput"
                class="w-full min-h-20 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                placeholder="advanced_summary, diagnostic_support"
              />
            </div>

            <div class="space-y-2">
              <Label>Limites de feature (uma por linha: code:valor, deixe vazio para ilimitado)</Label>
              <textarea
                v-model="featureLimitsInput"
                class="w-full min-h-20 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                placeholder="token_overage:0"
              />
            </div>
          </div>

          <div class="space-y-2">
            <Label>Observação</Label>
            <Input v-model="formNote" class="rounded-xl" placeholder="Ex.: Reajuste trimestral" />
          </div>

          <div class="flex flex-wrap gap-2">
            <Button
              class="rounded-full bg-slate-900 text-white"
              :disabled="saving"
              @click="saveVersion"
            >
              <Save class="w-4 h-4 mr-2" />
              {{ saving ? 'Salvando...' : editingVersionId ? 'Salvar edição' : 'Criar versão' }}
            </Button>

            <Button
              variant="outline"
              class="rounded-full"
              @click="applyFormFromPlan(formPlanCode || matrix?.default_plan_code || 'pro')"
            >
              <Plus class="w-4 h-4 mr-2" />
              Nova versão a partir do plano atual
            </Button>
          </div>
        </CardContent>
      </Card>

      <div class="space-y-6">
        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-lg">Plano efetivo agora</CardTitle>
            <CardDescription>
              Resolução por vigência em {{ formatDateTime(matrix?.as_of) }}.
            </CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div
              v-for="(plan, code) in matrix?.plans || {}"
              :key="code"
              class="p-3 rounded-2xl border border-slate-100 bg-slate-50/80"
            >
              <div class="flex items-center justify-between gap-2">
                <p class="font-semibold text-sm text-slate-900">{{ plan.plan_name }} ({{ code }})</p>
                <Badge variant="secondary">{{ plan.source || 'default' }}</Badge>
              </div>
              <p class="text-xs text-slate-500 mt-1">{{ formatCurrency(plan.subscription_amount, plan.currency) }} / {{ plan.billing_cycle }}</p>
              <div class="mt-2 flex gap-2">
                <Button size="sm" variant="ghost" class="rounded-full h-7 px-3" @click="applyFormFromPlan(code)">
                  Usar no formulário
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-lg">Simular preço por data</CardTitle>
            <CardDescription>
              Verifica qual versão é aplicada em uma data futura.
            </CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div class="space-y-2">
              <Label>Plano</Label>
              <select v-model="resolvePlanCode" class="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm">
                <option v-for="code in knownPlanCodes" :key="code" :value="code">{{ code }}</option>
              </select>
            </div>
            <div class="space-y-2">
              <Label>Data/Hora</Label>
              <Input v-model="resolveAtLocal" type="datetime-local" class="rounded-xl" />
            </div>
            <Button class="rounded-full" :disabled="resolving" @click="runResolve">
              {{ resolving ? 'Resolvendo...' : 'Resolver' }}
            </Button>

            <div v-if="resolvedPlan" class="p-3 rounded-2xl border border-emerald-100 bg-emerald-50/60">
              <p class="font-semibold text-sm text-emerald-900">{{ resolvedPlan.plan_name }} ({{ resolvedPlan.plan_code }})</p>
              <p class="text-xs text-emerald-800 mt-1">{{ formatCurrency(resolvedPlan.subscription_amount, resolvedPlan.currency) }} / {{ resolvedPlan.billing_cycle }}</p>
              <p class="text-xs text-emerald-700 mt-1">source: {{ resolvedPlan.source || 'default' }}</p>
            </div>
          </CardContent>
        </Card>
      </div>
    </section>

    <section class="grid grid-cols-1 xl:grid-cols-3 gap-6">
      <Card class="xl:col-span-2 rounded-3xl border-none shadow-sm">
        <CardHeader>
          <div class="flex flex-wrap items-center justify-between gap-3">
            <div>
              <CardTitle class="text-xl">Histórico de versões</CardTitle>
              <CardDescription>
                Regras passadas ficam bloqueadas para manter consistência histórica. Vigência em BRT (America/Sao_Paulo).
              </CardDescription>
            </div>

            <select
              v-model="selectedPlanFilter"
              class="rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700"
              @change="loadMatrix"
            >
              <option value="__all">Todos os planos</option>
              <option v-for="code in knownPlanCodes" :key="code" :value="code">{{ code }}</option>
            </select>
          </div>
        </CardHeader>
        <CardContent class="space-y-3">
          <div v-if="loading" class="text-sm text-slate-500">Carregando versões...</div>
          <div v-else-if="filteredVersions.length === 0" class="text-sm text-slate-500">Nenhuma versão encontrada.</div>

          <div
            v-for="version in filteredVersions"
            :key="version.id"
            class="p-4 rounded-2xl border border-slate-100 bg-white"
          >
            <div class="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p class="font-bold text-slate-900 text-sm">{{ version.plan_name }} ({{ version.plan_code }})</p>
                <p class="text-xs text-slate-500 mt-1">
                  Vigência: {{ formatDateTime(version.effective_from) }}
                  <span v-if="version.effective_from_brt" class="text-[11px] text-amber-700 block">BRT: {{ formatDateTime(version.effective_from_brt) }}</span>
                </p>
                <p class="text-xs text-slate-500">
                  {{ formatCurrency(version.subscription_amount, version.currency) }} / {{ version.billing_cycle }}
                </p>
              </div>

              <div class="flex flex-wrap items-center gap-2">
                <Badge v-if="version.timeline_status === 'scheduled'" variant="secondary">Futura</Badge>
                <Badge v-else-if="version.timeline_status === 'active'" variant="default">Em vigor</Badge>
                <Badge v-else variant="outline">Histórica</Badge>

                <Button
                  size="sm"
                  variant="outline"
                  class="rounded-full h-8"
                  :disabled="version.is_locked"
                  @click="applyFormFromVersion(version)"
                >
                  <Pencil class="w-3.5 h-3.5 mr-1" />
                  Editar
                </Button>

                <Button
                  size="sm"
                  variant="destructive"
                  class="rounded-full h-8"
                  :disabled="version.is_locked || deletingId === version.id"
                  @click="removeVersion(version)"
                >
                  <Trash2 class="w-3.5 h-3.5 mr-1" />
                  Remover
                </Button>
              </div>
            </div>

            <div class="mt-3 text-xs text-slate-500 flex flex-wrap gap-4">
              <span>checkout fee: {{ Number(version.checkout_fee_percent || 0).toFixed(2) }}%</span>
              <span>tokens: {{ Number(version.included_tokens_monthly || 0).toLocaleString('pt-BR') }}</span>
              <span>overage: {{ Number(version.token_overage_unit_price || 0).toLocaleString('pt-BR') }}</span>
            </div>

            <div class="mt-3 text-xs text-slate-700">
              <p class="font-semibold text-slate-800">Features</p>
              <div class="flex flex-wrap gap-2 mt-1">
                <span
                  v-for="feat in version.features_enabled || []"
                  :key="feat"
                  class="px-2 py-1 rounded-full bg-slate-100 text-slate-700"
                >
                  {{ feat }}
                </span>
                <span v-if="!version.features_enabled || version.features_enabled.length === 0" class="text-slate-400">Nenhuma feature habilitada.</span>
              </div>

              <div class="mt-2" v-if="version.feature_limits && Object.keys(version.feature_limits).length">
                <p class="font-semibold text-slate-800 text-[11px] uppercase">Limites</p>
                <div class="flex flex-wrap gap-2 mt-1">
                  <span
                    v-for="(val, code) in version.feature_limits"
                    :key="code"
                    class="px-2 py-1 rounded-full bg-amber-50 text-amber-800 border border-amber-100"
                  >
                    {{ code }}: {{ val ?? 'ilimitado' }}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card class="rounded-3xl border-none shadow-sm h-fit">
        <CardHeader>
          <CardTitle class="text-lg flex items-center gap-2">
            <History class="w-4 h-4" />
            Log de auditoria
          </CardTitle>
          <CardDescription>
            Alterações de CREATE/UPDATE/DELETE na matriz.
          </CardDescription>
        </CardHeader>
        <CardContent class="space-y-3">
          <div v-if="auditEntries.length === 0" class="text-xs text-slate-500">Sem eventos recentes.</div>

          <div
            v-for="entry in auditEntries"
            :key="entry.id"
            class="p-3 rounded-2xl border border-slate-100 bg-slate-50/70"
          >
            <div class="flex items-center justify-between gap-2">
              <Badge variant="outline">{{ entry.action || 'UPDATE' }}</Badge>
              <span class="text-[11px] text-slate-500">{{ formatDateTime(entry.timestamp) }}</span>
            </div>
            <p class="mt-1 text-xs text-slate-700 font-medium">{{ entry.doc_id }}</p>
            <p class="text-[11px] text-slate-500">user: {{ entry.user_id || '-' }}</p>
          </div>
        </CardContent>
      </Card>

      <Card class="rounded-3xl border-none shadow-sm h-fit">
        <CardHeader>
          <CardTitle class="text-lg">Grants customizados</CardTitle>
          <CardDescription>Concessões de features por usuário/tenant (owner only).</CardDescription>
        </CardHeader>
        <CardContent class="space-y-3">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div class="space-y-2">
              <Label>user_id</Label>
              <Input v-model="grantUserId" class="rounded-xl" placeholder="uid do usuário" />
            </div>
            <div class="space-y-2">
              <Label>tenant_id (psychologist)</Label>
              <Input v-model="grantTenantId" class="rounded-xl" placeholder="id do psicólogo" />
            </div>
            <div class="space-y-2">
              <Label>feature_code</Label>
              <Input v-model="grantFeatureCode" class="rounded-xl" placeholder="advanced_summary" />
            </div>
            <div class="space-y-2">
              <Label>Tipo</Label>
              <select v-model="grantType" class="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm">
                <option value="allow">allow</option>
                <option value="limit">limit</option>
              </select>
            </div>
            <div class="space-y-2">
              <Label>limit_value (opcional)</Label>
              <Input v-model.number="grantLimitValue" type="number" min="0" step="0.01" class="rounded-xl" />
            </div>
            <div class="space-y-2">
              <Label>expires_at (ISO opcional)</Label>
              <Input v-model="grantExpiresAt" type="datetime-local" class="rounded-xl" />
            </div>
          </div>

          <div class="flex gap-2">
            <Button class="rounded-full" @click="createGrant">Criar grant</Button>
            <Button variant="ghost" class="rounded-full" @click="loadGrants">Atualizar lista</Button>
          </div>

          <div class="space-y-2">
            <div v-if="grants.length === 0" class="text-xs text-slate-500">Nenhum grant cadastrado.</div>
            <div v-for="grant in grants" :key="grant.id" class="p-3 rounded-2xl border border-slate-100 bg-slate-50/70">
              <div class="flex items-center justify-between gap-2">
                <div>
                  <p class="text-sm font-semibold text-slate-900">{{ grant.feature_code }} • {{ grant.grant_type }}</p>
                  <p class="text-xs text-slate-500">user: {{ grant.user_id }} | tenant: {{ grant.tenant_id }}</p>
                  <p class="text-[11px] text-slate-500">expira: {{ grant.expires_at || 'sem expiração' }}</p>
                </div>
                <Button size="sm" variant="outline" class="rounded-full" @click="deleteGrant(grant.id)">Revogar</Button>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </section>
  </main>
</template>
