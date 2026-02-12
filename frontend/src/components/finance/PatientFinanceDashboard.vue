<script setup lang="ts">
import { computed, ref } from 'vue'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Spinner } from '@/components/ui/spinner'
import { Wallet, CreditCard, CalendarDays, Search } from 'lucide-vue-next'

interface PatientStatementPayload {
  patient: {
    name: string
    cpf?: string
  }
  appointments: Array<{
    id: string
    start_time: string
    status?: string
    amount?: number
  }>
  payments: Array<{
    id: string
    date: string
    description?: string
    amount: number
  }>
}

const patientId = ref('')
const statement = ref<PatientStatementPayload | null>(null)
const isLoading = ref(false)

const formatCurrency = (value: number) => {
  return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(value || 0)
}

const formatDate = (value: string) => {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Data invalida'
  return date.toLocaleDateString('pt-BR')
}

const totalSessionsAmount = computed(() => {
  return (statement.value?.appointments || []).reduce((sum, item) => sum + Number(item.amount || 0), 0)
})

const totalPaidAmount = computed(() => {
  return (statement.value?.payments || []).reduce((sum, item) => sum + Number(item.amount || 0), 0)
})

const estimatedOpenAmount = computed(() => totalSessionsAmount.value - totalPaidAmount.value)

const loadStatement = async () => {
  const id = patientId.value.trim()
  if (!id) {
    toast.error('Informe o ID do paciente para visualizar o financeiro.')
    return
  }
  try {
    isLoading.value = true
    statement.value = await api.get(`/finance/patient-statement/${id}`)
  } catch (error: any) {
    statement.value = null
    toast.error(error?.message || 'Nao foi possivel carregar o extrato do paciente.')
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <div class="flex flex-col gap-6 w-full max-w-5xl mx-auto pb-12">
    <header class="animate-fade-in-up">
      <h2 class="text-3xl font-bold text-slate-800 tracking-tight">Financeiro do Paciente</h2>
      <p class="text-slate-500 text-sm mt-1">Historico individual de sessoes, pagamentos e saldo estimado.</p>
    </header>

    <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
      <CardHeader class="pb-3">
        <CardTitle class="text-xl text-slate-900">Buscar extrato</CardTitle>
        <CardDescription>Use o ID do paciente para carregar as movimentacoes dessa conta.</CardDescription>
      </CardHeader>
      <CardContent class="grid grid-cols-1 md:grid-cols-[1fr_auto] gap-3 items-end">
        <div class="space-y-2">
          <Label>ID do paciente</Label>
          <Input v-model="patientId" class="neu-input border-none" placeholder="Ex.: patient_123" />
        </div>
        <Button class="rounded-full bg-slate-900 text-white" :disabled="isLoading" @click="loadStatement">
          <Spinner v-if="isLoading" class="w-4 h-4 mr-2" />
          <Search v-else class="w-4 h-4 mr-2" />
          Carregar extrato
        </Button>
      </CardContent>
    </Card>

    <template v-if="statement">
      <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card class="rounded-[1.6rem] border-none shadow-none neu-card bg-cyan-50/70">
          <CardHeader class="pb-2">
            <CardDescription>Total em sessoes</CardDescription>
            <CardTitle class="text-2xl text-cyan-700">{{ formatCurrency(totalSessionsAmount) }}</CardTitle>
          </CardHeader>
        </Card>
        <Card class="rounded-[1.6rem] border-none shadow-none neu-card bg-emerald-50/70">
          <CardHeader class="pb-2">
            <CardDescription>Total pago</CardDescription>
            <CardTitle class="text-2xl text-emerald-700">{{ formatCurrency(totalPaidAmount) }}</CardTitle>
          </CardHeader>
        </Card>
        <Card class="rounded-[1.6rem] border-none shadow-none neu-card bg-amber-50/70">
          <CardHeader class="pb-2">
            <CardDescription>Saldo estimado</CardDescription>
            <CardTitle class="text-2xl text-amber-700">{{ formatCurrency(estimatedOpenAmount) }}</CardTitle>
          </CardHeader>
        </Card>
      </div>

      <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
        <CardHeader class="pb-3">
          <CardTitle class="text-xl text-slate-900">{{ statement.patient.name || 'Paciente' }}</CardTitle>
          <CardDescription>CPF: {{ statement.patient.cpf || 'nao informado' }}</CardDescription>
        </CardHeader>
        <CardContent class="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div class="space-y-2">
            <p class="text-xs font-black uppercase tracking-wider text-slate-500 flex items-center gap-2">
              <CalendarDays class="w-4 h-4" />
              Sessoes
            </p>
            <div
              v-for="appointment in statement.appointments.slice(0, 12)"
              :key="appointment.id"
              class="rounded-2xl border border-slate-100 bg-slate-50 p-3 flex justify-between gap-3"
            >
              <div>
                <p class="text-sm font-semibold text-slate-900">{{ formatDate(appointment.start_time) }}</p>
                <p class="text-[11px] text-slate-500">{{ appointment.status || 'status nao informado' }}</p>
              </div>
              <p class="text-sm font-bold text-slate-900">{{ formatCurrency(Number(appointment.amount || 0)) }}</p>
            </div>
          </div>

          <div class="space-y-2">
            <p class="text-xs font-black uppercase tracking-wider text-slate-500 flex items-center gap-2">
              <CreditCard class="w-4 h-4" />
              Pagamentos
            </p>
            <div
              v-for="payment in statement.payments.slice(0, 12)"
              :key="payment.id"
              class="rounded-2xl border border-slate-100 bg-slate-50 p-3 flex justify-between gap-3"
            >
              <div>
                <p class="text-sm font-semibold text-slate-900">{{ payment.description || 'Pagamento' }}</p>
                <p class="text-[11px] text-slate-500">{{ formatDate(payment.date) }}</p>
              </div>
              <p class="text-sm font-bold text-emerald-700">{{ formatCurrency(payment.amount) }}</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </template>

    <Card v-else class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
      <CardContent class="py-10 text-center text-slate-500">
        <Wallet class="w-8 h-8 mx-auto mb-3 text-slate-400" />
        Nenhum extrato carregado ainda.
      </CardContent>
    </Card>
  </div>
</template>
