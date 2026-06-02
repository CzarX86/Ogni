<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Badge from '@/components/ui/badge'
import { Spinner } from '@/components/ui/spinner'
import { Building2, CircleDollarSign, Link2, MailPlus, RefreshCcw, UserCog } from 'lucide-vue-next'

interface PsychologistSummary {
  id: string
  name: string
  email: string
}

interface AccountantProfile {
  uid: string
  email?: string
  display_name?: string
  disabled: boolean
}

interface AccountantAssignment {
  id: string
  psychologist_id: string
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
}

interface AccountantLead {
  id: string
  name: string
  email: string
  office_name?: string
  price_per_psychologist?: number
  status: string
  created_at?: string | null
}

const isLoading = ref(true)
const isRefreshing = ref(false)
const isAssigningAccountant = ref(false)
const isUpsertingAccountantClaims = ref(false)
const removingAssignmentForPsychologist = ref<string | null>(null)

const psychologists = ref<PsychologistSummary[]>([])
const accountants = ref<AccountantProfile[]>([])
const accountantAssignments = ref<AccountantAssignment[]>([])
const accountantLeads = ref<AccountantLead[]>([])

const selectedPsychologistId = ref('')
const selectedAccountantUid = ref('')
const manualAccountantEmail = ref('')
const assignmentStatus = ref<'active' | 'inactive' | 'paused'>('active')
const assignmentBillingModel = ref<'mensal' | 'anual' | 'avulso'>('mensal')
const assignmentPayoutAmount = ref<number | undefined>(undefined)
const assignmentPsychologistChargeAmount = ref<number | undefined>(undefined)
const assignmentRelationshipCostAmount = ref<number | undefined>(0)
const assignmentAdditionalServicesRaw = ref('')

const availableAccountants = computed(() => accountants.value.filter((item) => !item.disabled))

const assignmentByPsychologistId = computed<Record<string, AccountantAssignment>>(() => {
  return accountantAssignments.value.reduce((acc, item) => {
    acc[item.psychologist_id] = item
    return acc
  }, {} as Record<string, AccountantAssignment>)
})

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

const formatCurrency = (value?: number) => (value || 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })

const fetchPsychologists = async () => {
  const data = await api.get('/admin/psychologists', { params: { limit: 250 } })
  psychologists.value = Array.isArray(data) ? data : []
}

const fetchAccountants = async () => {
  const data = await api.get('/admin/accountants')
  accountants.value = Array.isArray(data) ? data : []
}

const fetchAccountantAssignments = async () => {
  const data = await api.get('/admin/accountants/assignments')
  accountantAssignments.value = Array.isArray(data) ? data : []
}

const fetchAccountantLeads = async () => {
  const data = await api.get('/admin/accountants/leads', { params: { limit: 50 } })
  accountantLeads.value = Array.isArray(data) ? data : []
}

const fetchData = async (refresh = false) => {
  try {
    if (refresh) isRefreshing.value = true
    else isLoading.value = true

    await Promise.all([
      fetchPsychologists(),
      fetchAccountants(),
      fetchAccountantAssignments(),
      fetchAccountantLeads(),
    ])

    if (!selectedPsychologistId.value && psychologists.value.length > 0) {
      selectedPsychologistId.value = psychologists.value[0]?.id || ''
    }
  } catch (error: any) {
    console.error('Failed to load admin accountants:', error)
    toast.error(error?.message || 'Falha ao carregar dados de rede de contadores.')
  } finally {
    isLoading.value = false
    isRefreshing.value = false
  }
}

const parseAdditionalServices = (
  raw: string,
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
    toast.error('Selecione um psicologo para realizar o vinculo.')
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
    toast.success('Vinculo contador-psicologo realizado.')
    if (!selectedAccountantUid.value) {
      manualAccountantEmail.value = ''
    }
    await fetchData(true)
  } catch (error: any) {
    console.error('Failed to assign accountant:', error)
    toast.error(error?.message || 'Falha ao vincular contador ao psicologo.')
  } finally {
    isAssigningAccountant.value = false
  }
}

const removeAssignment = async (psychologistId: string) => {
  if (!window.confirm('Deseja remover o vinculo deste psicologo com o contador atual?')) {
    return
  }
  try {
    removingAssignmentForPsychologist.value = psychologistId
    await api.delete(`/admin/accountants/assignments/${psychologistId}`)
    toast.success('Vinculo removido com sucesso.')
    await fetchData(true)
  } catch (error: any) {
    console.error('Failed to remove accountant assignment:', error)
    toast.error(error?.message || 'Falha ao remover vinculo do contador.')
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
  toast.info('Lead carregado no formulario de vinculacao.')
}

onMounted(() => {
  void fetchData()
})
</script>

<template>
  <main class="admin-page flex-1 flex flex-col gap-5 w-full">
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
      <div>
        <h2 class="text-2xl font-black text-slate-900 tracking-tight">Rede de contadores</h2>
        <p class="text-slate-500 text-sm mt-1">Relacionamento entre psicologos e contadores com vinculos e termos comerciais.</p>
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
      <section class="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card class="xl:col-span-2 rounded-2xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-lg">Vinculacao contador-psicologo</CardTitle>
            <CardDescription>Aplicacao de claims e associacao operacional por tenant.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-4">
            <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div class="space-y-2">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Psicologo</p>
                <Select v-model="selectedPsychologistId">
                  <SelectTrigger class="rounded-xl bg-white">
                    <SelectValue placeholder="Selecione um psicologo" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem v-for="person in psychologists" :key="person.id" :value="person.id">
                      {{ person.name }} • {{ person.id }}
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div class="space-y-2">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Contador cadastrado</p>
                <Select v-model="selectedAccountantUid">
                  <SelectTrigger class="rounded-xl bg-white">
                    <SelectValue placeholder="Selecione um contador" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem v-for="accountant in availableAccountants" :key="accountant.uid" :value="accountant.uid">
                      {{ accountant.display_name || accountant.email || accountant.uid }}
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-[1fr_auto_auto] gap-2 items-end">
              <div class="space-y-2">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">E-mail manual</p>
                <Input v-model="manualAccountantEmail" class="rounded-xl" placeholder="contador@escritorio.com.br" />
              </div>
              <Button variant="outline" class="rounded-full" :disabled="isUpsertingAccountantClaims" @click="upsertAccountantClaims">
                <MailPlus class="w-4 h-4 mr-2" />
                {{ isUpsertingAccountantClaims ? 'Aplicando...' : 'Aplicar claims' }}
              </Button>
              <Button class="rounded-full bg-slate-900 text-white" :disabled="isAssigningAccountant" @click="assignAccountant">
                <UserCog class="w-4 h-4 mr-2" />
                {{ isAssigningAccountant ? 'Vinculando...' : 'Vincular contador' }}
              </Button>
            </div>

            <div class="rounded-xl border border-slate-100 bg-slate-50/60 p-3 space-y-3">
              <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Termos comerciais</p>

              <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div class="space-y-2">
                  <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Status do vinculo</p>
                  <Select v-model="assignmentStatus">
                    <SelectTrigger class="rounded-xl bg-white"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="active">active</SelectItem>
                      <SelectItem value="paused">paused</SelectItem>
                      <SelectItem value="inactive">inactive</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div class="space-y-2">
                  <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Modelo de cobranca</p>
                  <Select v-model="assignmentBillingModel">
                    <SelectTrigger class="rounded-xl bg-white"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="mensal">mensal</SelectItem>
                      <SelectItem value="anual">anual</SelectItem>
                      <SelectItem value="avulso">avulso</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div class="space-y-2">
                  <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Repasse (R$)</p>
                  <Input v-model.number="assignmentPayoutAmount" type="number" min="0" step="0.01" class="rounded-xl bg-white" />
                </div>
                <div class="space-y-2">
                  <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Cobranca (R$)</p>
                  <Input v-model.number="assignmentPsychologistChargeAmount" type="number" min="0" step="0.01" class="rounded-xl bg-white" />
                </div>
                <div class="space-y-2">
                  <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Custo relacao (R$)</p>
                  <Input v-model.number="assignmentRelationshipCostAmount" type="number" min="0" step="0.01" class="rounded-xl bg-white" />
                </div>
              </div>

              <div class="space-y-2">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Servicos adicionais (1 por linha)</p>
                <textarea
                  v-model="assignmentAdditionalServicesRaw"
                  class="w-full min-h-24 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800"
                  placeholder="IRPF|350|oneoff|4|2026|Declaracao anual"
                />
              </div>
            </div>

            <div class="rounded-xl border border-slate-100 overflow-hidden">
              <div class="hidden md:grid md:grid-cols-[2fr_2fr_2fr_auto] px-3 py-2 bg-slate-50 text-[11px] font-bold uppercase tracking-widest text-slate-500">
                <span>Psicologo</span>
                <span>Contador</span>
                <span>Termos</span>
                <span>Acoes</span>
              </div>

              <div
                v-for="person in psychologists"
                :key="person.id"
                class="grid grid-cols-1 md:grid-cols-[2fr_2fr_2fr_auto] items-center gap-2 px-3 py-3 border-t border-slate-100 first:border-t-0"
              >
                <div>
                  <p class="font-semibold text-slate-900 text-sm">{{ person.name }}</p>
                  <p class="text-xs text-slate-500">{{ person.id }}</p>
                </div>

                <div>
                  <template v-if="assignmentByPsychologistId[person.id]">
                    <p class="font-medium text-slate-900 text-sm">
                      {{ assignmentByPsychologistId[person.id]?.accountant_name || assignmentByPsychologistId[person.id]?.accountant_email || assignmentByPsychologistId[person.id]?.accountant_uid }}
                    </p>
                    <p class="text-xs text-slate-500">{{ assignmentByPsychologistId[person.id]?.accountant_email || assignmentByPsychologistId[person.id]?.accountant_uid }}</p>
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
                    <p class="text-xs text-slate-500">repasse {{ formatCurrency(assignmentByPsychologistId[person.id]?.payout_amount) }}</p>
                    <p class="text-xs text-slate-500">cobranca {{ formatCurrency(assignmentByPsychologistId[person.id]?.psychologist_charge_amount) }}</p>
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

        <Card class="rounded-2xl border-none shadow-sm h-fit">
          <CardHeader>
            <CardTitle class="text-lg">Leads de contadores</CardTitle>
            <CardDescription>Captacao da landing publica de parceria.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div v-if="accountantLeads.length === 0" class="text-sm text-slate-500 py-2">Nenhuma proposta recebida ainda.</div>

            <div v-for="lead in accountantLeads" :key="lead.id" class="p-3 rounded-xl border border-slate-100 bg-slate-50/70">
              <div class="flex items-start justify-between gap-2">
                <div>
                  <p class="font-semibold text-slate-900 text-sm">{{ lead.name }}</p>
                  <p class="text-xs text-slate-500">{{ lead.email }}</p>
                </div>
                <Badge variant="secondary">{{ lead.status || 'new' }}</Badge>
              </div>

              <div class="mt-2 space-y-1 text-xs text-slate-600">
                <p v-if="lead.office_name" class="flex items-center gap-1.5">
                  <Building2 class="w-3.5 h-3.5" />
                  {{ lead.office_name }}
                </p>
                <p v-if="typeof lead.price_per_psychologist === 'number'" class="flex items-center gap-1.5">
                  <CircleDollarSign class="w-3.5 h-3.5" />
                  {{ lead.price_per_psychologist.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' }) }} por psicologo
                </p>
                <p v-if="lead.created_at" class="text-slate-500">Recebido em {{ formatDate(lead.created_at) }}</p>
              </div>

              <div class="mt-2">
                <Button size="sm" variant="outline" class="rounded-full" @click="prefillAccountantLead(lead)">Carregar no formulario</Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </section>
    </template>
  </main>
</template>
