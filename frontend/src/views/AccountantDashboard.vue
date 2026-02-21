<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Spinner } from '@/components/ui/spinner'
import { Download, FileBarChart2, ShieldCheck, CheckCircle2, Clock3, Users, Wallet } from 'lucide-vue-next'

interface PermissionsPayload {
  is_owner?: boolean
  is_accountant?: boolean
  roles?: string[]
}

interface AccountantRelationshipFinance {
  payout_amount: number
  psychologist_charge_amount: number
  relationship_cost_amount: number
  additional_total: number
  gross: number
  net: number
  additional_services: Array<{
    name: string
    amount: number
    billing_type: string
  }>
}

interface AccountantRelationship {
  psychologist_id: string
  psychologist_name: string
  psychologist_email?: string | null
  accountant_uid?: string | null
  billing_model: string
  status: 'active' | 'inactive' | 'paused'
  assigned_at?: string | null
  finance: AccountantRelationshipFinance
}

interface AccountantPortfolioPayload {
  scope: {
    month: number
    year: number
  }
  summary: {
    psychologists_count: number
    active_count: number
    gross: number
    cost: number
    net: number
    payout: number
    charge: number
    additional_total: number
  }
  relationships: AccountantRelationship[]
}

interface AccountantSettlementPayload {
  scope: {
    month: number
    year: number
  }
  totals: {
    gross: number
    cost: number
    net: number
    payout: number
    charge: number
    additional_total: number
  }
  kpis: {
    psychologists_count: number
    active_count: number
  }
}

interface AccountantDashboardPayload {
  scope: {
    psychologist_id: string
    month: number
    year: number
  }
  totals: {
    revenue: number
    expense: number
    balance: number
  }
  kpis: {
    entries: number
    documents: number
    counterparties: number
  }
  pending_receivables: {
    count: number
    amount: number
  }
  entries: Array<{
    id: string
    date: string
    type: string
    amount: number
    description: string
    counterparty_ref?: string | null
  }>
  documents: Array<{
    id: string
    type: string
    number?: string
    issued_at?: string | null
    status?: string
    amount?: number
    url?: string
  }>
  month_close: {
    is_closed: boolean
    closed_at?: string | null
    closed_by?: string | null
  }
}

interface MonthCloseResponse {
  message: string
  closure_id: string
  checklist: Array<{ id: string; label: string; done: boolean }>
}

const now = new Date()
const selectedMonth = ref(now.getMonth() + 1)
const selectedYear = ref(now.getFullYear())
const selectedPsychologistId = ref('')

const permissions = ref<PermissionsPayload | null>(null)
const portfolio = ref<AccountantPortfolioPayload | null>(null)
const settlement = ref<AccountantSettlementPayload | null>(null)
const dashboard = ref<AccountantDashboardPayload | null>(null)
const closeResult = ref<MonthCloseResponse | null>(null)

const isLoadingPermissions = ref(true)
const isLoadingPortfolio = ref(false)
const isLoadingSettlement = ref(false)
const isLoadingDashboard = ref(false)
const isExporting = ref(false)
const isClosingMonth = ref(false)

const years = [2024, 2025, 2026, 2027]

const isAuthorized = computed(() => {
  const roles = permissions.value?.roles || []
  return !!permissions.value?.is_owner || roles.includes('accountant')
})

const activeRelationship = computed(() => {
  const relationships = portfolio.value?.relationships || []
  return relationships.find((item) => item.psychologist_id === selectedPsychologistId.value) || null
})

const monthName = (month: number) => {
  return new Date(2000, month - 1, 1).toLocaleString('pt-BR', { month: 'long' })
}

const formatCurrency = (value: number) => {
  return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(value || 0)
}

const formatDate = (value?: string | null) => {
  if (!value) return 'Não informado'
  const parsed = new Date(value)
  if (Number.isNaN(parsed.getTime())) return 'Não informado'
  return parsed.toLocaleString('pt-BR')
}

const fetchPermissions = async () => {
  try {
    isLoadingPermissions.value = true
    permissions.value = await api.get('/psychologists/permissions')
  } catch (error: any) {
    toast.error(error?.message || 'Falha ao carregar permissões de acesso.')
  } finally {
    isLoadingPermissions.value = false
  }
}

const fetchPortfolio = async () => {
  try {
    isLoadingPortfolio.value = true
    portfolio.value = await api.get('/finance/accountant/portfolio', {
      params: {
        month: selectedMonth.value,
        year: selectedYear.value,
      },
    })
    const relationships = portfolio.value?.relationships || []
    if (relationships.length > 0) {
      const hasSelected = relationships.some((item) => item.psychologist_id === selectedPsychologistId.value)
      if (!hasSelected) {
        selectedPsychologistId.value = relationships[0]?.psychologist_id || ''
      }
    } else {
      selectedPsychologistId.value = ''
    }
  } catch (error: any) {
    portfolio.value = null
    toast.error(error?.message || 'Falha ao carregar carteira de psicólogos.')
  } finally {
    isLoadingPortfolio.value = false
  }
}

const fetchSettlement = async () => {
  try {
    isLoadingSettlement.value = true
    settlement.value = await api.get('/finance/accountant/settlement', {
      params: {
        month: selectedMonth.value,
        year: selectedYear.value,
      },
    })
  } catch (error: any) {
    settlement.value = null
    toast.error(error?.message || 'Falha ao carregar financeiro do contador.')
  } finally {
    isLoadingSettlement.value = false
  }
}

const fetchPsychologistDashboard = async () => {
  if (!selectedPsychologistId.value) {
    dashboard.value = null
    return
  }
  try {
    isLoadingDashboard.value = true
    closeResult.value = null
    dashboard.value = await api.get('/finance/accountant/dashboard', {
      params: {
        psychologist_id: selectedPsychologistId.value,
        month: selectedMonth.value,
        year: selectedYear.value,
      },
    })
  } catch (error: any) {
    dashboard.value = null
    toast.error(error?.message || 'Falha ao carregar detalhe financeiro do psicólogo.')
  } finally {
    isLoadingDashboard.value = false
  }
}

const refreshAll = async () => {
  await Promise.all([fetchPortfolio(), fetchSettlement()])
  await fetchPsychologistDashboard()
}

const exportReport = async () => {
  if (!selectedPsychologistId.value) return
  try {
    isExporting.value = true
    const report = await api.get('/finance/accountant/export', {
      params: {
        psychologist_id: selectedPsychologistId.value,
        month: selectedMonth.value,
        year: selectedYear.value,
      },
    })
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `relatorio_contador_${selectedPsychologistId.value}_${selectedYear.value}_${String(selectedMonth.value).padStart(2, '0')}.json`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)
    toast.success('Relatório financeiro exportado.')
  } catch (error: any) {
    toast.error(error?.message || 'Não foi possível exportar o relatório.')
  } finally {
    isExporting.value = false
  }
}

const runMonthClose = async () => {
  if (!selectedPsychologistId.value) return
  try {
    isClosingMonth.value = true
    closeResult.value = await api.post('/finance/accountant/routines/close-month', {
      month: selectedMonth.value,
      year: selectedYear.value,
      psychologist_id: selectedPsychologistId.value,
    })
    toast.success('Rotina de fechamento executada.')
    await fetchPsychologistDashboard()
  } catch (error: any) {
    toast.error(error?.message || 'Falha ao executar rotina de fechamento.')
  } finally {
    isClosingMonth.value = false
  }
}

watch([selectedMonth, selectedYear], async () => {
  if (!isAuthorized.value) return
  await refreshAll()
})

watch(selectedPsychologistId, async () => {
  if (!isAuthorized.value) return
  await fetchPsychologistDashboard()
})

onMounted(async () => {
  await fetchPermissions()
  if (isAuthorized.value) {
    await refreshAll()
  }
})
</script>

<template>
  <div class="flex flex-col gap-6 w-full max-w-6xl mx-auto pb-12">
    <header class="animate-fade-in-up">
      <h2 class="text-3xl font-bold text-slate-800 tracking-tight">Portal do Contador</h2>
      <p class="text-slate-500 text-sm mt-1">Carteira de psicólogos sob sua administração e operações financeiras do relacionamento.</p>
    </header>

    <Card v-if="isLoadingPermissions" class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
      <CardContent class="py-12 flex justify-center">
        <Spinner class="w-8 h-8 text-slate-700" />
      </CardContent>
    </Card>

    <Card v-else-if="!isAuthorized" class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
      <CardHeader>
        <CardTitle class="text-xl text-slate-800 flex items-center gap-2">
          <ShieldCheck class="w-5 h-5 text-slate-700" />
          Acesso restrito
        </CardTitle>
        <CardDescription>
          Esta área está disponível apenas para usuários com role de contador ou admin.
        </CardDescription>
      </CardHeader>
    </Card>

    <template v-else>
      <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
        <CardHeader class="pb-4">
          <CardTitle class="text-xl text-slate-800">Competência</CardTitle>
          <CardDescription>Defina o período para consolidar carteira, repasses e detalhamento por psicólogo.</CardDescription>
        </CardHeader>
        <CardContent class="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
          <div class="space-y-2">
            <Label>Mês</Label>
            <Select v-model="selectedMonth">
              <SelectTrigger class="neu-input border-none">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem v-for="m in 12" :key="m" :value="m">{{ monthName(m) }}</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div class="space-y-2">
            <Label>Ano</Label>
            <Select v-model="selectedYear">
              <SelectTrigger class="neu-input border-none">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem v-for="year in years" :key="year" :value="year">{{ year }}</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div class="md:col-span-2 flex flex-wrap gap-3">
            <Button class="rounded-full bg-slate-900 text-white" :disabled="isLoadingPortfolio || isLoadingSettlement || isLoadingDashboard" @click="refreshAll">
              <Spinner v-if="isLoadingPortfolio || isLoadingSettlement || isLoadingDashboard" class="w-4 h-4 mr-2" />
              Atualizar dados
            </Button>
          </div>
        </CardContent>
      </Card>

      <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card class="rounded-[1.5rem] border-none shadow-none neu-card bg-emerald-50/70">
          <CardHeader class="pb-2">
            <CardDescription>Ganho Bruto</CardDescription>
            <CardTitle class="text-2xl text-emerald-700">{{ formatCurrency(settlement?.totals.gross || 0) }}</CardTitle>
          </CardHeader>
        </Card>
        <Card class="rounded-[1.5rem] border-none shadow-none neu-card bg-rose-50/70">
          <CardHeader class="pb-2">
            <CardDescription>Custos do Relacionamento</CardDescription>
            <CardTitle class="text-2xl text-rose-700">{{ formatCurrency(settlement?.totals.cost || 0) }}</CardTitle>
          </CardHeader>
        </Card>
        <Card class="rounded-[1.5rem] border-none shadow-none neu-card bg-paper">
          <CardHeader class="pb-2">
            <CardDescription>Receita Líquida</CardDescription>
            <CardTitle class="text-2xl text-slate-900">{{ formatCurrency(settlement?.totals.net || 0) }}</CardTitle>
          </CardHeader>
        </Card>
        <Card class="rounded-[1.5rem] border-none shadow-none neu-card bg-paper">
          <CardHeader class="pb-2">
            <CardDescription>Psicólogos Ativos</CardDescription>
            <CardTitle class="text-2xl text-slate-900">{{ settlement?.kpis.active_count || 0 }} / {{ settlement?.kpis.psychologists_count || 0 }}</CardTitle>
          </CardHeader>
        </Card>
      </div>

      <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
        <CardHeader class="pb-4">
          <CardTitle class="text-xl text-slate-800 flex items-center gap-2">
            <Users class="w-5 h-5" />
            Carteira de Psicólogos
          </CardTitle>
          <CardDescription>
            Estes são os psicólogos vinculados à sua administração contábil. Selecione um para abrir o detalhamento.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div v-if="isLoadingPortfolio && !portfolio" class="py-10 flex justify-center">
            <Spinner class="w-8 h-8 text-slate-700" />
          </div>
          <div v-else-if="(portfolio?.relationships || []).length === 0" class="text-sm text-slate-500 py-6">
            Você ainda não possui psicólogos vinculados ao seu painel.
          </div>
          <div v-else class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <button
              v-for="relation in portfolio?.relationships"
              :key="relation.psychologist_id"
              class="text-left p-5 rounded-2xl transition-all border"
              :class="[
                selectedPsychologistId === relation.psychologist_id
                  ? 'bg-slate-900 text-white border-slate-900 shadow-xl'
                  : 'bg-white border-slate-200 hover:border-slate-300'
              ]"
              @click="selectedPsychologistId = relation.psychologist_id"
            >
              <div class="flex items-start justify-between gap-3">
                <div>
                  <p class="font-bold">{{ relation.psychologist_name }}</p>
                  <p class="text-xs mt-1" :class="selectedPsychologistId === relation.psychologist_id ? 'text-slate-300' : 'text-slate-500'">
                    {{ relation.psychologist_email || relation.psychologist_id }}
                  </p>
                </div>
                <span
                  class="text-[10px] px-2 py-1 rounded-full font-bold uppercase tracking-wider"
                  :class="relation.status === 'active'
                    ? (selectedPsychologistId === relation.psychologist_id ? 'bg-emerald-500/20 text-emerald-200' : 'bg-emerald-100 text-emerald-700')
                    : (selectedPsychologistId === relation.psychologist_id ? 'bg-slate-700 text-slate-200' : 'bg-slate-100 text-slate-600')"
                >
                  {{ relation.status }}
                </span>
              </div>
              <div class="mt-4 grid grid-cols-2 gap-2 text-xs">
                <div>
                  <p :class="selectedPsychologistId === relation.psychologist_id ? 'text-slate-300' : 'text-slate-500'">Repasse Base</p>
                  <p class="font-semibold">{{ formatCurrency(relation.finance.payout_amount) }}</p>
                </div>
                <div>
                  <p :class="selectedPsychologistId === relation.psychologist_id ? 'text-slate-300' : 'text-slate-500'">Líquido</p>
                  <p class="font-semibold">{{ formatCurrency(relation.finance.net) }}</p>
                </div>
              </div>
            </button>
          </div>
        </CardContent>
      </Card>

      <Card v-if="activeRelationship" class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
        <CardHeader class="pb-4">
          <CardTitle class="text-xl text-slate-800 flex items-center gap-2">
            <Wallet class="w-5 h-5" />
            Financeiro do Relacionamento: {{ activeRelationship.psychologist_name }}
          </CardTitle>
          <CardDescription>
            Modelo: {{ activeRelationship.billing_model }} • Vínculo: {{ activeRelationship.status }}
          </CardDescription>
        </CardHeader>
        <CardContent class="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div class="p-4 rounded-2xl bg-slate-50">
            <p class="text-xs text-slate-500">Repasse Base</p>
            <p class="font-semibold text-slate-900 mt-1">{{ formatCurrency(activeRelationship.finance.payout_amount) }}</p>
          </div>
          <div class="p-4 rounded-2xl bg-slate-50">
            <p class="text-xs text-slate-500">Serviços Adicionais</p>
            <p class="font-semibold text-slate-900 mt-1">{{ formatCurrency(activeRelationship.finance.additional_total) }}</p>
          </div>
          <div class="p-4 rounded-2xl bg-slate-50">
            <p class="text-xs text-slate-500">Custos</p>
            <p class="font-semibold text-slate-900 mt-1">{{ formatCurrency(activeRelationship.finance.relationship_cost_amount) }}</p>
          </div>
          <div class="p-4 rounded-2xl bg-slate-50">
            <p class="text-xs text-slate-500">Líquido</p>
            <p class="font-semibold text-slate-900 mt-1">{{ formatCurrency(activeRelationship.finance.net) }}</p>
          </div>
        </CardContent>
      </Card>

      <Card v-if="isLoadingDashboard && !dashboard" class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
        <CardContent class="py-12 flex justify-center">
          <Spinner class="w-8 h-8 text-slate-700" />
        </CardContent>
      </Card>

      <template v-else-if="dashboard">
        <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
          <CardHeader class="pb-4">
            <CardTitle class="text-xl text-slate-800">Detalhamento Contábil do Psicólogo</CardTitle>
            <CardDescription>
              Psicólogo: <strong>{{ dashboard.scope.psychologist_id }}</strong> •
              Período: {{ monthName(dashboard.scope.month) }}/{{ dashboard.scope.year }}
            </CardDescription>
          </CardHeader>
          <CardContent class="flex flex-wrap gap-3">
            <Button class="rounded-full bg-slate-900 text-white" :disabled="isLoadingDashboard" @click="fetchPsychologistDashboard">
              <Spinner v-if="isLoadingDashboard" class="w-4 h-4 mr-2" />
              Atualizar psicólogo
            </Button>
            <Button class="rounded-full" variant="outline" :disabled="isExporting || !selectedPsychologistId" @click="exportReport">
              <Spinner v-if="isExporting" class="w-4 h-4 mr-2" />
              <Download v-else class="w-4 h-4 mr-2" />
              Exportar relatório
            </Button>
            <Button class="rounded-full" variant="outline" :disabled="isClosingMonth || !selectedPsychologistId" @click="runMonthClose">
              <Spinner v-if="isClosingMonth" class="w-4 h-4 mr-2" />
              <CheckCircle2 v-else class="w-4 h-4 mr-2" />
              Executar fechamento
            </Button>
          </CardContent>
        </Card>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Card class="rounded-[1.5rem] border-none shadow-none neu-card bg-emerald-50/70">
            <CardHeader class="pb-2">
              <CardDescription>Receita</CardDescription>
              <CardTitle class="text-2xl text-emerald-700">{{ formatCurrency(dashboard.totals.revenue) }}</CardTitle>
            </CardHeader>
          </Card>
          <Card class="rounded-[1.5rem] border-none shadow-none neu-card bg-rose-50/70">
            <CardHeader class="pb-2">
              <CardDescription>Despesa</CardDescription>
              <CardTitle class="text-2xl text-rose-700">{{ formatCurrency(dashboard.totals.expense) }}</CardTitle>
            </CardHeader>
          </Card>
          <Card class="rounded-[1.5rem] border-none shadow-none neu-card bg-paper">
            <CardHeader class="pb-2">
              <CardDescription>Saldo</CardDescription>
              <CardTitle class="text-2xl text-slate-900">{{ formatCurrency(dashboard.totals.balance) }}</CardTitle>
            </CardHeader>
          </Card>
        </div>

        <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
          <CardHeader class="pb-4">
            <CardTitle class="text-xl text-slate-800 flex items-center gap-2">
              <FileBarChart2 class="w-5 h-5" />
              Movimentações Financeiras (anonimizadas)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div class="overflow-x-auto">
              <table class="w-full text-sm">
                <thead>
                  <tr class="text-left text-slate-500 border-b border-slate-200/70">
                    <th class="py-3 pr-4">Data</th>
                    <th class="py-3 pr-4">Tipo</th>
                    <th class="py-3 pr-4">Descrição</th>
                    <th class="py-3 pr-4">Ref.</th>
                    <th class="py-3 text-right">Valor</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="entry in dashboard.entries" :key="entry.id" class="border-b border-slate-100">
                    <td class="py-3 pr-4 text-slate-600">{{ formatDate(entry.date) }}</td>
                    <td class="py-3 pr-4">
                      <span
                        :class="[
                          'px-2 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider',
                          entry.type === 'receita' ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'
                        ]"
                      >
                        {{ entry.type }}
                      </span>
                    </td>
                    <td class="py-3 pr-4 text-slate-800">{{ entry.description }}</td>
                    <td class="py-3 pr-4 text-slate-500">{{ entry.counterparty_ref || '-' }}</td>
                    <td class="py-3 text-right font-semibold text-slate-900">{{ formatCurrency(entry.amount) }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <p v-if="dashboard.entries.length === 0" class="text-sm text-slate-500 py-8 text-center">Nenhum lançamento no período.</p>
          </CardContent>
        </Card>

        <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
          <CardHeader class="pb-4">
            <CardTitle class="text-xl text-slate-800">Documentos Financeiros</CardTitle>
            <CardDescription>Notas fiscais e comprovantes vinculados ao período selecionado.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div v-for="doc in dashboard.documents" :key="doc.id" class="p-4 rounded-2xl bg-slate-50 flex items-center justify-between gap-4">
              <div>
                <p class="font-semibold text-slate-900">{{ doc.type.toUpperCase() }} <span v-if="doc.number">#{{ doc.number }}</span></p>
                <p class="text-xs text-slate-500">Emissão: {{ formatDate(doc.issued_at) }} • Status: {{ doc.status || 'available' }}</p>
              </div>
              <a v-if="doc.url" :href="doc.url" target="_blank" rel="noopener noreferrer" class="text-xs font-semibold text-slate-700 underline">Abrir</a>
            </div>
            <p v-if="dashboard.documents.length === 0" class="text-sm text-slate-500 py-4">Nenhum documento fiscal encontrado para este período.</p>
          </CardContent>
        </Card>

        <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
          <CardHeader class="pb-4">
            <CardTitle class="text-xl text-slate-800 flex items-center gap-2">
              <Clock3 class="w-5 h-5" />
              Rotinas Contábeis
            </CardTitle>
            <CardDescription>Histórico de execução e checklist do fechamento mensal.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div class="p-4 rounded-2xl bg-slate-50">
              <p class="text-sm text-slate-700">
                Fechamento do mês:
                <strong>{{ dashboard.month_close.is_closed ? 'concluído' : 'pendente' }}</strong>
              </p>
              <p v-if="dashboard.month_close.is_closed" class="text-xs text-slate-500 mt-1">
                Encerrado em {{ formatDate(dashboard.month_close.closed_at) }} por {{ dashboard.month_close.closed_by || 'usuário não identificado' }}.
              </p>
            </div>

            <div v-if="closeResult" class="p-4 rounded-2xl bg-emerald-50/70 border border-emerald-100">
              <p class="text-sm font-semibold text-emerald-800 mb-2">{{ closeResult.message }}</p>
              <ul class="space-y-1">
                <li v-for="item in closeResult.checklist" :key="item.id" class="text-sm text-slate-700">
                  {{ item.done ? 'OK' : 'Pendente' }} - {{ item.label }}
                </li>
              </ul>
            </div>
          </CardContent>
        </Card>
      </template>
    </template>
  </div>
</template>
