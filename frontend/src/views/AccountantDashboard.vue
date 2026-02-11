<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Spinner } from '@/components/ui/spinner'
import { Download, FileBarChart2, ShieldCheck, CheckCircle2, Clock3 } from 'lucide-vue-next'

interface PermissionsPayload {
  is_owner?: boolean
  is_accountant?: boolean
  roles?: string[]
  accountant_psychologist_ids?: string[]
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
const dashboard = ref<AccountantDashboardPayload | null>(null)
const closeResult = ref<MonthCloseResponse | null>(null)
const isLoadingPermissions = ref(true)
const isLoadingDashboard = ref(false)
const isExporting = ref(false)
const isClosingMonth = ref(false)

const years = [2024, 2025, 2026, 2027]

const allowedPsychologistIds = computed(() => permissions.value?.accountant_psychologist_ids || [])
const isOwner = computed(() => !!permissions.value?.is_owner)
const isAuthorized = computed(() => {
  const roles = permissions.value?.roles || []
  return !!permissions.value?.is_owner || roles.includes('accountant')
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

const buildParams = () => {
  const params: Record<string, any> = {
    month: selectedMonth.value,
    year: selectedYear.value
  }
  if (selectedPsychologistId.value) {
    params.psychologist_id = selectedPsychologistId.value
  }
  return params
}

const fetchPermissions = async () => {
  try {
    isLoadingPermissions.value = true
    const data: PermissionsPayload = await api.get('/psychologists/permissions')
    permissions.value = data

    if (!selectedPsychologistId.value && data.accountant_psychologist_ids?.length) {
      selectedPsychologistId.value = data.accountant_psychologist_ids[0] ?? ''
    }
  } catch (error: any) {
    toast.error(error?.message || 'Falha ao carregar permissões de acesso.')
  } finally {
    isLoadingPermissions.value = false
  }
}

const fetchDashboard = async () => {
  try {
    isLoadingDashboard.value = true
    closeResult.value = null
    dashboard.value = await api.get('/finance/accountant/dashboard', { params: buildParams() })
  } catch (error: any) {
    dashboard.value = null
    toast.error(error?.message || 'Falha ao carregar painel do contador.')
  } finally {
    isLoadingDashboard.value = false
  }
}

const exportReport = async () => {
  try {
    isExporting.value = true
    const report = await api.get('/finance/accountant/export', { params: buildParams() })
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `relatorio_contador_${selectedYear.value}_${String(selectedMonth.value).padStart(2, '0')}.json`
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
  try {
    isClosingMonth.value = true
    const payload = {
      month: selectedMonth.value,
      year: selectedYear.value,
      psychologist_id: selectedPsychologistId.value || undefined
    }
    closeResult.value = await api.post('/finance/accountant/routines/close-month', payload)
    toast.success('Rotina de fechamento executada.')
    await fetchDashboard()
  } catch (error: any) {
    toast.error(error?.message || 'Falha ao executar rotina de fechamento.')
  } finally {
    isClosingMonth.value = false
  }
}

onMounted(async () => {
  await fetchPermissions()
  if (isAuthorized.value) {
    await fetchDashboard()
  }
})
</script>

<template>
  <div class="flex flex-col gap-6 w-full max-w-6xl mx-auto pb-12">
    <header class="animate-fade-in-up">
      <h2 class="text-3xl font-bold text-slate-800 tracking-tight">Portal do Contador</h2>
      <p class="text-slate-500 text-sm mt-1">Acesso restrito a documentos e informações financeiras por psicólogo.</p>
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
          <CardTitle class="text-xl text-slate-800">Filtros do Período</CardTitle>
          <CardDescription>Selecione mês, ano e escopo do psicólogo para consolidar os dados.</CardDescription>
        </CardHeader>
        <CardContent class="grid grid-cols-1 md:grid-cols-4 gap-4">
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

          <div class="space-y-2 md:col-span-2">
            <Label>Psicólogo (Tenant)</Label>
            <template v-if="!isOwner && allowedPsychologistIds.length > 0">
              <Select v-model="selectedPsychologistId">
                <SelectTrigger class="neu-input border-none">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem v-for="pid in allowedPsychologistIds" :key="pid" :value="pid">{{ pid }}</SelectItem>
                </SelectContent>
              </Select>
            </template>
            <template v-else>
              <Input v-model="selectedPsychologistId" class="neu-input border-none" placeholder="UID do psicólogo (opcional para admin)" />
            </template>
          </div>

          <div class="md:col-span-4 flex flex-wrap gap-3 pt-2">
            <Button class="rounded-full bg-slate-900 text-white" :disabled="isLoadingDashboard" @click="fetchDashboard">
              <Spinner v-if="isLoadingDashboard" class="w-4 h-4 mr-2" />
              Atualizar Painel
            </Button>
            <Button class="rounded-full" variant="outline" :disabled="isExporting || !dashboard" @click="exportReport">
              <Spinner v-if="isExporting" class="w-4 h-4 mr-2" />
              <Download v-else class="w-4 h-4 mr-2" />
              Gerar Relatório
            </Button>
            <Button class="rounded-full" variant="outline" :disabled="isClosingMonth || !dashboard" @click="runMonthClose">
              <Spinner v-if="isClosingMonth" class="w-4 h-4 mr-2" />
              <CheckCircle2 v-else class="w-4 h-4 mr-2" />
              Executar Fechamento Mensal
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card v-if="isLoadingDashboard && !dashboard" class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
        <CardContent class="py-12 flex justify-center">
          <Spinner class="w-8 h-8 text-slate-700" />
        </CardContent>
      </Card>

      <template v-else-if="dashboard">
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

        <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Card class="rounded-[1.5rem] border-none shadow-none neu-card bg-paper">
            <CardHeader class="pb-2">
              <CardDescription>Lançamentos</CardDescription>
              <CardTitle class="text-xl text-slate-900">{{ dashboard.kpis.entries }}</CardTitle>
            </CardHeader>
          </Card>
          <Card class="rounded-[1.5rem] border-none shadow-none neu-card bg-paper">
            <CardHeader class="pb-2">
              <CardDescription>Documentos Fiscais</CardDescription>
              <CardTitle class="text-xl text-slate-900">{{ dashboard.kpis.documents }}</CardTitle>
            </CardHeader>
          </Card>
          <Card class="rounded-[1.5rem] border-none shadow-none neu-card bg-paper">
            <CardHeader class="pb-2">
              <CardDescription>Pendências de Recebimento</CardDescription>
              <CardTitle class="text-xl text-slate-900">{{ dashboard.pending_receivables.count }} ({{ formatCurrency(dashboard.pending_receivables.amount) }})</CardTitle>
            </CardHeader>
          </Card>
        </div>

        <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
          <CardHeader class="pb-4">
            <CardTitle class="text-xl text-slate-800 flex items-center gap-2">
              <FileBarChart2 class="w-5 h-5" />
              Movimentações Financeiras (anonimizadas)
            </CardTitle>
            <CardDescription>
              Psicólogo: <strong>{{ dashboard.scope.psychologist_id }}</strong> •
              Período: {{ monthName(dashboard.scope.month) }}/{{ dashboard.scope.year }}
            </CardDescription>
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
