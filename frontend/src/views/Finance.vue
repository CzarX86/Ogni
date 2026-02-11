<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { api } from '../services/api'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'
import { Settings, Trash2, AlertCircle, TrendingUp, Download, Calculator, FileText, Briefcase, User } from 'lucide-vue-next'
import { Spinner } from '@/components/ui/spinner'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'

const dashboardData = ref<any>(null)
const isLoading = ref(true)
const recurringExpenses = ref<any[]>([])
const pendingSessions = ref<any[]>([])
const patientBalances = ref<any[]>([])
const activeTab = ref('overview')

const isSubmittingExpense = ref(false)
const isSubmittingRecord = ref(false)
const isExporting = ref(false)
const deletingId = ref<string | null>(null)
const markingPaidId = ref<string | null>(null)

const STATUS = {
  PAID: 'pago',
  CANCELED: 'canceled'
} as const

const exportDate = ref({
  month: new Date().getMonth() + 1,
  year: new Date().getFullYear()
})

const newExpense = ref({
  description: '',
  amount: 0,
  type: 'fixo',
  percentage: 0
})

const newRecord = ref({
  description: '',
  amount: 0,
  type: 'receita',
  date: new Date().toISOString().split('T')[0]
})

const fetchDashboard = async () => {
  try {
    isLoading.value = true
    dashboardData.value = await api.get('/finance/dashboard')
    recurringExpenses.value = await api.get('/finance/recurring-expenses')
    
    // Fetch pending sessions (Completed but not Paid)
    const allAppointments = await api.get('/appointments/')
    
    const now = new Date()
    pendingSessions.value = allAppointments.filter((a: any) => {
      const isPast = new Date(a.start_time) < now
      const status = (a.status || '').toLowerCase()
      return isPast && status !== STATUS.PAID && status !== STATUS.CANCELED
    })

    // Fetch patients to show balances
    const patients = await api.get('/patients/')
    patientBalances.value = await Promise.all(patients.map(async (p: any) => {
        const balance = await api.get(`/finance/patient-balance/${p.id}`)
        return { ...p, balance: balance || { sessions_allowed: 0, sessions_used: 0, balance_amount: 0 } }
    }))

  } catch (error: any) {
    console.error('Failed to fetch finance data:', error)
    if (error.message?.includes('401')) {
      window.location.href = '/login'
    }
  } finally {
    isLoading.value = false
  }
}

const exportToAccountant = async () => {
    try {
        isExporting.value = true
        const data = await api.get('/finance/export-accountant', { 
            params: { month: exportDate.value.month, year: exportDate.value.year }
        })
        
        // Create a blob and download as JSON (could be CSV in the future)
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = `financeiro_contador_${exportDate.value.month}_${exportDate.value.year}.json`
        document.body.appendChild(a)
        a.click()
        document.body.removeChild(a)
        URL.revokeObjectURL(url)
    } catch (error) {
        console.error('Export failed:', error)
    } finally {
        isExporting.value = false
    }
}

const addExpense = async () => {
  if (!newExpense.value.description) return
  try {
    isSubmittingExpense.value = true
    await api.post('/finance/recurring-expenses', newExpense.value)
    newExpense.value = { description: '', amount: 0, type: 'fixo', percentage: 0 }
    await fetchDashboard()
  } catch (error) {
     console.error('Failed to add expense:', error)
  } finally {
    isSubmittingExpense.value = false
  }
}

const addRecord = async () => {
  if (!newRecord.value.description) return
  try {
    isSubmittingRecord.value = true
    await api.post('/finance/records', newRecord.value)
    newRecord.value = { description: '', amount: 0, type: 'receita', date: new Date().toISOString().split('T')[0] }
    await fetchDashboard()
  } catch (error) {
    console.error('Failed to add record:', error)
  } finally {
    isSubmittingRecord.value = false
  }
}

const deleteExpense = async (id: string) => {
  if (!confirm('Deseja excluir esta despesa recorrente?')) return
  try {
    deletingId.value = id
    await api.delete(`/finance/recurring-expenses/${id}`)
    await fetchDashboard()
  } catch (error) {
    console.error('Failed to delete expense:', error)
  } finally {
    deletingId.value = null
  }
}

const deleteRecord = async (id: string) => {
  if (!confirm('Deseja excluir este lançamento?')) return
  try {
    deletingId.value = id
    await api.delete(`/finance/records/${id}`)
    await fetchDashboard()
  } catch (error) {
    console.error('Failed to delete record:', error)
  } finally {
    deletingId.value = null
  }
}

const markAsPaid = async (appointmentId: string) => {
  if (!confirm('Deseja marcar esta sessão como paga?')) return
  try {
    markingPaidId.value = appointmentId
    await api.patch(`/appointments/${appointmentId}`, null, { params: { status: STATUS.PAID } })
    await fetchDashboard()
  } catch (error) {
    console.error('Failed to mark as paid:', error)
  } finally {
    markingPaidId.value = null
  }
}

onMounted(fetchDashboard)

const formatCurrency = (value: number) => {
  return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(value ?? 0)
}
</script>

<template>
  <div class="flex flex-col gap-6 w-full max-w-5xl mx-auto pb-12">
    <header class="animate-fade-in-up">
      <h2 class="text-3xl font-bold text-slate-800 tracking-tight">Financeiro</h2>
      <p class="text-slate-500 text-sm mt-1">Visão geral de faturamento e despesas mensais.</p>
    </header>

    <div v-if="isLoading && !dashboardData" class="flex justify-center py-20"><Spinner class="w-10 h-10 text-slate-900" /></div>

    <div v-else>
      <Tabs v-model="activeTab" class="w-full">
        <TabsList class="bg-paper neu-input p-1 rounded-2xl mb-8 flex flex-wrap gap-1 border-none shadow-none overflow-x-auto">
          <TabsTrigger value="overview" class="rounded-xl px-4 md:px-8 transition-all duration-300 data-[state=active]:bg-paper data-[state=active]:neu-card-sm data-[state=active]:shadow-none border-none">Visão Geral</TabsTrigger>
          <TabsTrigger value="pending" class="rounded-xl px-4 md:px-8 transition-all duration-300 data-[state=active]:bg-paper data-[state=active]:neu-card-sm data-[state=active]:shadow-none border-none flex gap-2">
              Pendente 
              <span v-if="pendingSessions.length" class="bg-red-500 text-white text-[10px] px-1.5 py-0.5 rounded-full font-black animate-pulse">{{ pendingSessions.length }}</span>
          </TabsTrigger>
          <TabsTrigger value="packages" class="rounded-xl px-4 md:px-8 transition-all duration-300 data-[state=active]:bg-paper data-[state=active]:neu-card-sm data-[state=active]:shadow-none border-none">Pacotes</TabsTrigger>
          <TabsTrigger value="accountant" class="rounded-xl px-4 md:px-8 transition-all duration-300 data-[state=active]:bg-paper data-[state=active]:neu-card-sm data-[state=active]:shadow-none border-none">Contador</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
          <div v-if="dashboardData" class="grid grid-cols-1 md:grid-cols-2 gap-6 animate-fade-in-up delay-75">
            <Card class="rounded-[2.5rem] border-none shadow-none neu-card bg-emerald-50/40 overflow-hidden hover:shadow-2xl transition-all duration-700">
              <CardHeader class="pb-2">
                <CardTitle class="text-emerald-900 text-xl font-bold">Realizado</CardTitle>
                <CardDescription class="text-emerald-700/60 font-medium">Faturamento já liquidado</CardDescription>
              </CardHeader>
              <CardContent class="pt-4">
                <div class="flex flex-col gap-6">
                  <div>
                    <p class="text-[10px] font-black text-emerald-600 uppercase tracking-widest mb-1">Receita Total</p>
                    <p class="text-4xl font-black text-emerald-900 tracking-tight">{{ formatCurrency(dashboardData.realized.revenue) }}</p>
                  </div>
                  <div class="flex justify-between items-end border-t border-emerald-900/10 pt-6">
                    <div>
                      <p class="text-[10px] font-black text-slate-400 uppercase tracking-widest">Despesas</p>
                      <p class="text-xl font-bold text-red-600">{{ formatCurrency(dashboardData.realized.expense) }}</p>
                    </div>
                    <div class="text-right">
                      <p class="text-[10px] font-black text-slate-400 uppercase tracking-widest">Saldo Líquido</p>
                      <p class="text-2xl font-black text-slate-900">{{ formatCurrency(dashboardData.realized.balance) }}</p>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card class="rounded-[2.5rem] border-none shadow-none neu-card bg-emerald-50/40 overflow-hidden hover:shadow-2xl transition-all duration-700">
              <CardHeader class="pb-2">
                <CardTitle class="text-emerald-900 text-xl font-bold">Previsto</CardTitle>
                <CardDescription class="text-emerald-700/60 font-medium">Projeção baseada em recorrência</CardDescription>
              </CardHeader>
              <CardContent class="pt-4">
                <div class="flex flex-col gap-6">
                  <div>
                    <p class="text-[10px] font-black text-emerald-600 uppercase tracking-widest mb-1">Faturamento Estimado</p>
                    <p class="text-4xl font-black text-emerald-900 tracking-tight">{{ formatCurrency(dashboardData.forecast.revenue) }}</p>
                  </div>
                  <div class="flex justify-between items-end border-t border-emerald-900/10 pt-6">
                    <div>
                      <p class="text-[10px] font-black text-slate-400 uppercase tracking-widest">Despesas Previstas</p>
                      <p class="text-xl font-bold text-red-600">{{ formatCurrency(dashboardData.forecast.expense) }}</p>
                    </div>
                    <div class="text-right">
                      <p class="text-[10px] font-black text-slate-400 uppercase tracking-widest">Saldo Estimado</p>
                      <p class="text-2xl font-black text-slate-900">{{ formatCurrency(dashboardData.forecast.balance) }}</p>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          <!-- Trend Chart -->
          <Card v-if="dashboardData && dashboardData.trend" class="rounded-[2.5rem] border-none shadow-none neu-card bg-paper overflow-hidden animate-fade-in-up delay-100 mt-8">
            <CardHeader class="pb-2">
              <CardTitle class="text-xl font-bold text-slate-800">Tendência Financeira</CardTitle>
              <CardDescription class="text-slate-500">Histórico de receita e despesa nos últimos 6 meses.</CardDescription>
            </CardHeader>
            <CardContent class="pt-8 pb-10">
              <div class="flex items-end justify-between h-48 gap-4 px-4 overflow-x-auto custom-scrollbar">
                <div v-for="item in dashboardData.trend" :key="item.month" class="flex-1 flex flex-col items-center gap-3 h-full justify-end min-w-[60px]">
                  <div class="flex gap-1 items-end h-full w-full justify-center">
                    <div 
                      class="w-3 bg-emerald-400 rounded-t-lg transition-all duration-1000 hover:bg-emerald-500 relative group cursor-pointer"
                      :style="{ height: `${Math.min((item.revenue / (Math.max(...dashboardData.trend.map((t:any) => t.revenue + t.expense)) || 1)) * 100, 100)}%` }"
                    >
                      <div class="absolute -top-10 left-1/2 -translate-x-1/2 bg-slate-900 text-white text-[10px] px-2 py-1 rounded opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap z-10 shadow-xl pointer-events-none">
                        Rec: {{ formatCurrency(item.revenue) }}
                      </div>
                    </div>
                    <div 
                      class="w-3 bg-red-400 rounded-t-lg transition-all duration-1000 hover:bg-red-500 relative group cursor-pointer"
                      :style="{ height: `${Math.min((item.expense / (Math.max(...dashboardData.trend.map((t:any) => t.revenue + t.expense)) || 1)) * 100, 100)}%` }"
                    >
                       <div class="absolute -top-10 left-1/2 -translate-x-1/2 bg-slate-900 text-white text-[10px] px-2 py-1 rounded opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap z-10 shadow-xl pointer-events-none">
                        Desp: {{ formatCurrency(item.expense) }}
                      </div>
                    </div>
                  </div>
                  <p class="text-[10px] font-black text-slate-400 uppercase tracking-tighter">{{ item.month }}</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <!-- Recurring Expenses -->
          <Card class="rounded-[2.5rem] border-none shadow-none neu-card bg-paper overflow-hidden animate-fade-in-up delay-150">
            <CardHeader class="border-b border-slate-200/20 pb-6">
              <CardTitle class="text-xl font-bold text-slate-800">Despesas Recorrentes</CardTitle>
              <CardDescription class="text-slate-500">Configure custos operacionais fixos ou variáveis.</CardDescription>
            </CardHeader>
            <CardContent class="pt-8">
              <div class="grid grid-cols-1 md:grid-cols-4 gap-4 items-end mb-10">
              <div class="space-y-2"><Label class="ml-1 text-slate-500">Descrição</Label><Input v-model="newExpense.description" placeholder="Ex: Aluguel da Sala" class="neu-input border-none" /></div>
              <div class="space-y-2"><Label class="ml-1 text-slate-500">Tipo</Label><Select v-model="newExpense.type"><SelectTrigger class="bg-paper neu-input border-none"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="fixo">Valor Fixo</SelectItem><SelectItem value="percentual">Percentual (%)</SelectItem></SelectContent></Select></div>
              <div class="space-y-2"><Label class="ml-1 text-slate-500">{{ newExpense.type === 'fixo' ? 'Valor (R$)' : 'Porcentagem (%)' }}</Label><Input v-if="newExpense.type === 'fixo'" type="number" v-model.number="newExpense.amount" class="neu-input border-none" /><Input v-else type="number" v-model.number="newExpense.percentage" class="neu-input border-none" /></div>
                <Button @click="addExpense" :disabled="isSubmittingExpense" variant="neu" class="rounded-full bg-slate-900 text-white h-12 hover:scale-105 active:scale-95 transition-all duration-300 shadow-md">
                   <Spinner v-if="isSubmittingExpense" class="w-4 h-4 mr-2" />
                   Adicionar
                </Button>
              </div>

              <Separator class="opacity-20 my-8" />

              <div class="flex flex-col gap-3">
                <div v-for="expense in recurringExpenses" :key="expense.id" class="flex flex-col gap-3 sm:flex-row sm:justify-between sm:items-center p-5 rounded-3xl bg-paper neu-card-sm border-none hover:bg-white/80 transition-all group">
                  <div class="flex items-center gap-4">
                    <div class="w-10 h-10 rounded-2xl bg-slate-100 flex items-center justify-center text-slate-400 group-hover:bg-slate-900 group-hover:text-white transition-all">
                      <Settings class="w-4 h-4" />
                    </div>
                    <div>
                      <p class="font-bold text-slate-800">{{ expense.description }}</p>
                      <p class="text-[10px] text-slate-400 font-black uppercase tracking-widest">{{ expense.type }}</p>
                    </div>
                  </div>
                  <div class="flex items-center gap-4 sm:gap-6 w-full sm:w-auto justify-between sm:justify-end">
                    <p class="font-black text-slate-900 text-lg">
                      {{ expense.type === 'fixo' ? formatCurrency(expense.amount) : `${expense.percentage}%` }}
                    </p>
                    <div v-if="deletingId === expense.id" class="p-2"><Spinner class="w-4 h-4 text-slate-400" /></div>
                    <Button v-else variant="ghost" size="icon" @click="deleteExpense(expense.id)" class="text-slate-300 hover:text-red-500 rounded-full opacity-100 md:opacity-0 md:group-hover:opacity-100 transition-all">
                      <Trash2 class="w-4 h-4" />
                    </Button>
                  </div>
                </div>
                <div v-if="recurringExpenses.length === 0" class="text-center py-10"><p class="text-slate-400 italic text-sm">Nenhuma despesa cadastrada.</p></div>
              </div>
            </CardContent>
          </Card>

          <!-- Manual Record Form -->
          <Card class="rounded-[2.5rem] border-none shadow-none neu-card bg-paper overflow-hidden animate-fade-in-up delay-175 mb-8">
            <CardHeader class="pb-4">
              <CardTitle class="text-xl font-bold text-slate-800">Novo Lançamento Manual</CardTitle>
              <CardDescription class="text-slate-500">Adicione receitas ou despesas pontuais.</CardDescription>
            </CardHeader>
            <CardContent>
              <div class="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
                <div class="space-y-2">
                  <Label class="ml-1 text-slate-500">Descrição</Label>
                  <Input v-model="newRecord.description" placeholder="Ex: Venda de Livro" class="neu-input border-none" />
                </div>
                <div class="space-y-2">
                  <Label class="ml-1 text-slate-500">Tipo</Label>
                  <Select v-model="newRecord.type">
                    <SelectTrigger class="bg-paper neu-input border-none">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="receita">Receita (+)</SelectItem>
                      <SelectItem value="despesa">Despesa (-)</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div class="space-y-2">
                  <Label class="ml-1 text-slate-500">Valor (R$)</Label>
                  <Input type="number" v-model.number="newRecord.amount" class="neu-input border-none" />
                </div>
                <Button @click="addRecord" :disabled="isSubmittingRecord" variant="neu" class="rounded-full bg-slate-900 text-white h-12 hover:scale-105 active:scale-95 transition-all duration-300 shadow-md">
                   <Spinner v-if="isSubmittingRecord" class="w-4 h-4 mr-2" />
                   Lançar
                </Button>
              </div>
            </CardContent>
          </Card>

          <!-- History -->
          <Card v-if="dashboardData" class="rounded-[2.5rem] border-none shadow-none neu-card bg-paper overflow-hidden animate-fade-in-up delay-200">
            <CardHeader class="border-b border-slate-200/20 pb-6">
              <div class="flex justify-between items-center">
                <CardTitle class="text-xl font-bold text-slate-800">Últimos Lançamentos</CardTitle>
              </div>
            </CardHeader>
            <CardContent class="pt-6">
              <div class="flex flex-col gap-2">
                <div v-for="record in dashboardData.records" :key="record.id" class="flex flex-col gap-3 sm:flex-row sm:justify-between sm:items-center p-4 rounded-2xl bg-paper neu-card-sm border-none hover:bg-white/40 transition-all group">
                  <div class="flex items-center gap-4">
                    <div :class="['w-10 h-10 rounded-2xl flex items-center justify-center font-bold text-lg shadow-sm', record.type === 'receita' ? 'bg-emerald-100 text-emerald-600' : 'bg-red-100 text-red-600']">
                      {{ record.type === 'receita' ? '+' : '-' }}
                    </div>
                    <div>
                        <p class="text-md font-bold text-slate-800 group-hover:tracking-tight transition-all">{{ record.description }}</p>
                        <p class="text-[10px] text-slate-400 font-black uppercase tracking-widest">{{ new Date(record.date).toLocaleDateString('pt-BR') }}</p>
                    </div>
                  </div>
                  <div class="flex items-center gap-4 sm:gap-6 w-full sm:w-auto justify-between sm:justify-end">
                    <p :class="['text-lg font-black', record.type === 'receita' ? 'text-emerald-600' : 'text-red-600']">
                      {{ formatCurrency(record.amount) }}
                    </p>
                    <div v-if="deletingId === record.id" class="p-2"><Spinner class="w-4 h-4 text-slate-400" /></div>
                    <Button v-else variant="ghost" size="icon" @click="deleteRecord(record.id)" class="text-slate-300 hover:text-red-500 rounded-full opacity-100 md:opacity-0 md:group-hover:opacity-100 transition-all">
                      <Trash2 class="w-4 h-4" />
                    </Button>
                  </div>
                </div>
                <div v-if="dashboardData.records.length === 0" class="text-center py-16"><p class="text-slate-400 italic text-sm">Nenhum lançamento este mês.</p></div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="pending" class="animate-in fade-in slide-in-from-bottom-4 duration-500">
          <Card class="rounded-[2.5rem] border-none shadow-none neu-card bg-paper overflow-hidden">
            <CardHeader class="pb-8">
              <CardTitle class="text-2xl font-bold text-slate-800">Sessões Pendentes</CardTitle>
              <CardDescription class="text-slate-500">Sessões realizadas que ainda não constam como pagas.</CardDescription>
            </CardHeader>
            <CardContent>
              <div class="grid gap-3">
                 <div v-for="app in pendingSessions" :key="app.id" class="flex flex-col gap-3 sm:flex-row sm:justify-between sm:items-center p-6 rounded-3xl bg-paper neu-card-sm border-none hover:bg-white/80 transition-all group">
	                   <div class="flex items-center gap-4 w-full sm:w-auto justify-between sm:justify-end">
                     <div class="w-12 h-12 rounded-2xl bg-amber-100 flex items-center justify-center text-amber-600 shadow-sm">
                        <AlertCircle class="w-6 h-6" />
                     </div>
                     <div>
                        <p class="font-bold text-slate-800 text-lg">{{ app.patient_name || 'Paciente' }}</p>
                        <p class="text-[10px] font-black text-slate-400 uppercase tracking-widest">{{ new Date(app.start_time).toLocaleDateString('pt-BR', { day: '2-digit', month: 'long' }) }} • {{ app.status }}</p>
                     </div>
                   </div>
                   <div class="flex items-center gap-4">
                      <p class="font-black text-slate-900 text-xl">{{ formatCurrency(app.amount || 0) }}</p>
	                      <Button :disabled="markingPaidId === app.id" variant="neu" class="rounded-full bg-slate-900 text-white hover:scale-105 transition-all text-xs h-9 px-4 min-w-[110px] sm:min-w-[120px]" @click="markAsPaid(app.id)">
                        <Spinner v-if="markingPaidId === app.id" class="w-3 h-3 mr-2" />
                        Receber Agora
                      </Button>
                   </div>
                 </div>
                 <div v-if="pendingSessions.length === 0" class="flex flex-col items-center justify-center py-20 opacity-40">
                    <TrendingUp class="w-12 h-12 mb-4" />
                    <p class="italic">Tudo em dia! Nenhuma pendência encontrada.</p>
                 </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="packages" class="animate-in fade-in slide-in-from-bottom-4 duration-500">
            <Card class="rounded-[2.5rem] border-none shadow-none neu-card bg-paper overflow-hidden">
                <CardHeader class="pb-8">
                    <CardTitle class="text-2xl font-bold text-slate-800">Controles de Pacotes & Saldos</CardTitle>
                    <CardDescription class="text-slate-500">Gerencie sessões pré-pagas e créditos de pacientes.</CardDescription>
                </CardHeader>
                <CardContent>
                    <div class="grid gap-4">
                        <div v-for="pb in patientBalances" :key="pb.id" class="flex flex-col gap-3 sm:flex-row sm:justify-between sm:items-center p-6 rounded-3xl bg-paper neu-card-sm border-none hover:bg-white/80 transition-all group">
                            <div class="flex items-center gap-4">
                                <div class="w-12 h-12 rounded-2xl bg-emerald-100 flex items-center justify-center text-emerald-600 shadow-sm">
                                    <User class="w-6 h-6" />
                                </div>
                                <div>
                                    <p class="font-bold text-slate-800 text-lg">{{ pb.name }}</p>
                                    <p class="text-[10px] font-black text-slate-400 uppercase tracking-widest">{{ pb.payment_modality === 'pacote_mensal' ? 'Pacote Mensal' : 'Por Sessão' }}</p>
                                </div>
                            </div>
                            <div class="flex flex-wrap items-center gap-4 sm:gap-8 w-full sm:w-auto justify-between sm:justify-end">
                                <div class="text-center">
                                    <p class="text-[10px] font-black text-slate-400 uppercase tracking-widest">Sessões Usadas</p>
                                    <p class="font-black text-slate-900 text-xl">{{ pb.balance?.sessions_used || 0 }} / {{ pb.balance?.sessions_allowed || 0 }}</p>
                                </div>
                                <div class="text-center">
                                    <p class="text-[10px] font-black text-slate-400 uppercase tracking-widest">Saldo</p>
                                    <p :class="['font-black text-xl', (pb.balance?.balance_amount || 0) < 0 ? 'text-red-500' : 'text-emerald-600']">
                                        {{ formatCurrency(pb.balance?.balance_amount || 0) }}
                                    </p>
                                </div>
                                <Button variant="ghost" size="icon" class="rounded-full text-slate-400 hover:text-slate-900" title="Ver Extrato" @click="$router.push(`/financeiro/extrato/${pb.id}`)">
                                    <FileText class="w-5 h-5" />
                                </Button>
                            </div>
                        </div>
                    </div>
                </CardContent>
            </Card>
        </TabsContent>

        <TabsContent value="accountant" class="animate-in fade-in slide-in-from-bottom-4 duration-500">
            <Card class="rounded-[2.5rem] border-none shadow-none neu-card bg-paper overflow-hidden">
                <CardHeader class="pb-8">
                    <CardTitle class="text-2xl font-bold text-slate-800">Portal do Contador</CardTitle>
                    <CardDescription class="text-slate-500">Exporte dados consolidados para sua contabilidade.</CardDescription>
                </CardHeader>
                <CardContent class="flex flex-col gap-8">
                    <div class="flex flex-col md:flex-row gap-6 items-end bg-paper neu-card-sm p-8 rounded-[2rem] border-none shadow-none">
                        <div class="space-y-2 flex-1">
                            <Label class="ml-1 text-slate-500">Mês de Referência</Label>
                            <Select v-model="exportDate.month">
                                <SelectTrigger class="bg-paper neu-input border-none shadow-none"><SelectValue /></SelectTrigger>
                                <SelectContent>
                                    <SelectItem v-for="m in 12" :key="m" :value="m">{{ new Date(2000, m - 1).toLocaleString('pt-BR', { month: 'long' }) }}</SelectItem>
                                </SelectContent>
                            </Select>
                        </div>
                        <div class="space-y-2 flex-1">
                            <Label class="ml-1 text-slate-500">Ano</Label>
                            <Select v-model="exportDate.year">
                                <SelectTrigger class="bg-paper neu-input border-none shadow-none"><SelectValue /></SelectTrigger>
                                <SelectContent>
                                    <SelectItem :value="2024">2024</SelectItem>
                                    <SelectItem :value="2025">2025</SelectItem>
                                    <SelectItem :value="2026">2026</SelectItem>
                                </SelectContent>
                            </Select>
                        </div>
                        <Button :disabled="isExporting" @click="exportToAccountant" class="rounded-full bg-slate-900 text-white h-12 px-10 hover:scale-105 active:scale-95 transition-all shadow-xl flex gap-2">
                            <Spinner v-if="isExporting" class="w-4 h-4" />
                            <Download v-else class="w-4 h-4" />
                            Exportar Movimentação
                        </Button>
                    </div>

                    <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
                        <div class="p-6 rounded-3xl bg-emerald-50/50 neu-card-sm border-none shadow-none">
                            <Briefcase class="w-8 h-8 text-emerald-500 mb-4" />
                            <h4 class="font-bold text-slate-800 mb-1">Upload de NFs</h4>
                            <p class="text-xs text-slate-500">Em breve: Seu contador poderá subir as notas diretamente aqui.</p>
                        </div>
                        <div class="p-6 rounded-3xl bg-emerald-50/50 neu-card-sm border-none shadow-none">
                            <Calculator class="w-8 h-8 text-emerald-500 mb-4" />
                            <h4 class="font-bold text-slate-800 mb-1">Resumo de Impostos</h4>
                            <p class="text-xs text-slate-500">Projeção automática de DARF e carnê-leão baseada no faturamento.</p>
                        </div>
                        <div class="p-6 rounded-3xl bg-amber-50/50 neu-card-sm border-none shadow-none">
                            <FileText class="w-8 h-8 text-amber-500 mb-4" />
                            <h4 class="font-bold text-slate-800 mb-1">Livro Caixa</h4>
                            <p class="text-xs text-slate-500">Relatório formatado pronto para importação no sistema da Receita.</p>
                        </div>
                    </div>
                </CardContent>
            </Card>
        </TabsContent>
      </Tabs>
    </div>
  </div>
</template>
