<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { useAuth } from '@/composables/useAuth'
import { usePerspective } from '@/composables/usePerspective'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { getSessionValue, setSessionValue } from '@/services/clientStorage'
import Badge from '@/components/ui/badge.vue'
import { Spinner } from '@/components/ui/spinner'
import { Wallet, CreditCard, AlertCircle, Download, FileText, Check, RefreshCcw } from 'lucide-vue-next'

type PatientOption = {
  id: string
  name: string
  cpf?: string | null
  email?: string | null
  phone?: string | null
}

type StatementAppointment = {
  id: string
  start_time: string
  status?: string
  amount?: number
  payment_confirmed?: boolean
}

type StatementPayment = {
  id: string
  date: string
  description?: string
  amount: number
  status?: string
  appointment_id?: string
  payment_proof_url?: string
  invoice_url?: string
}

interface PatientStatementPayload {
  patient: {
    name: string
    cpf?: string
  }
  appointments: StatementAppointment[]
  payments: StatementPayment[]
}

type InstallmentItem = {
  id: string
  dueDate: string
  amount: number
  estimated: boolean
}

const PATIENT_CONTEXT_KEY = 'patient_portal_context_id'

const route = useRoute()
const { user } = useAuth()
const { isActualOwner } = usePerspective()

const patientId = ref('')
const patientOptions = ref<PatientOption[]>([])
const statement = ref<PatientStatementPayload | null>(null)
const contextNotice = ref('')
const contextError = ref('')

const isLoadingPatients = ref(false)
const isLoadingStatement = ref(false)

const selectedTaxYear = ref(String(new Date().getFullYear() - 1))
const taxPayerMode = ref<'self' | 'dependent'>('self')
const taxPayerName = ref('')
const taxPayerCpf = ref('')
const invoiceHolderName = ref('')
const invoiceHolderCpf = ref('')

const normalizeText = (value: unknown) => String(value || '').trim().toLowerCase()

const toDate = (value: string) => {
  const parsed = new Date(value)
  return Number.isNaN(parsed.getTime()) ? null : parsed
}

const formatCurrency = (value: number) => {
  return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(value || 0)
}

const formatDate = (value: string) => {
  const date = toDate(value)
  if (!date) return 'Data invalida'
  return date.toLocaleDateString('pt-BR')
}

const parseQueryPatientId = () => {
  const raw = route.query.patient_id ?? route.query.patientId
  if (Array.isArray(raw)) return String(raw[0] || '').trim()
  return String(raw || '').trim()
}

const onlyDigits = (value: string) => String(value || '').replace(/\D+/g, '')

const normalizeEmail = (value: unknown) => String(value || '').trim().toLowerCase()

const readStoredPatientId = () => String(getSessionValue(PATIENT_CONTEXT_KEY) || '').trim()

const persistPatientContext = (id: string) => {
  if (!id) return
  setSessionValue(PATIENT_CONTEXT_KEY, id)
}

const isPreviewMode = computed(() => isActualOwner.value)

const resolveStatusLabel = (status: string | undefined) => {
  const normalized = normalizeText(status)
  if (normalized === 'pago') return 'Pago'
  if (normalized === 'canceled' || normalized === 'cancelado') return 'Cancelado'
  if (normalized === 'completed') return 'Concluido'
  if (normalized === 'pending' || normalized === 'pending_confirmation') return 'Em analise'
  return 'Pago'
}

const resolveStatusClass = (label: string) => {
  if (label === 'Pago') return 'bg-emerald-100 text-emerald-700 border-emerald-200'
  if (label === 'Cancelado') return 'bg-red-100 text-red-700 border-red-200'
  if (label === 'Concluido') return 'bg-cyan-100 text-cyan-700 border-cyan-200'
  return 'bg-amber-100 text-amber-700 border-amber-200'
}

const paymentsSorted = computed(() => {
  return [...(statement.value?.payments || [])].sort((a, b) => {
    return (toDate(b.date)?.getTime() || 0) - (toDate(a.date)?.getTime() || 0)
  })
})

const appointmentsSorted = computed(() => {
  return [...(statement.value?.appointments || [])].sort((a, b) => {
    return (toDate(b.start_time)?.getTime() || 0) - (toDate(a.start_time)?.getTime() || 0)
  })
})

const estimatedInstallmentValue = computed(() => {
  const paymentValues = paymentsSorted.value.map((item) => Number(item.amount || 0)).filter((item) => item > 0)
  if (paymentValues.length > 0) {
    return paymentValues.reduce((sum, item) => sum + item, 0) / paymentValues.length
  }
  const appointmentValues = appointmentsSorted.value
    .map((item) => Number(item.amount || 0))
    .filter((item) => item > 0)
  if (appointmentValues.length > 0) {
    return appointmentValues.reduce((sum, item) => sum + item, 0) / appointmentValues.length
  }
  return 0
})

const paidAppointmentIds = computed(() => {
  const ids = new Set<string>()
  for (const appointment of appointmentsSorted.value) {
    if (appointment.payment_confirmed || normalizeText(appointment.status) === 'pago') {
      ids.add(appointment.id)
    }
  }
  for (const payment of paymentsSorted.value) {
    if (payment.appointment_id) ids.add(payment.appointment_id)
  }
  return ids
})

const isBillableAppointment = (appointment: StatementAppointment) => {
  const status = normalizeText(appointment.status)
  return status !== 'canceled' && status !== 'cancelado' && status !== 'noshow'
}

const resolveInstallmentAmount = (appointment: StatementAppointment) => {
  const explicitAmount = Number(appointment.amount || 0)
  if (explicitAmount > 0) {
    return { amount: explicitAmount, estimated: false }
  }
  return { amount: estimatedInstallmentValue.value, estimated: true }
}

const overdueInstallments = computed<InstallmentItem[]>(() => {
  const today = new Date()
  today.setHours(0, 0, 0, 0)

  return appointmentsSorted.value
    .filter((appointment) => {
      const dueDate = toDate(appointment.start_time)
      if (!dueDate) return false
      return (
        isBillableAppointment(appointment) &&
        !paidAppointmentIds.value.has(appointment.id) &&
        dueDate.getTime() < today.getTime()
      )
    })
    .map((appointment) => {
      const resolved = resolveInstallmentAmount(appointment)
      return {
        id: appointment.id,
        dueDate: appointment.start_time,
        amount: resolved.amount,
        estimated: resolved.estimated,
      }
    })
    .sort((a, b) => (toDate(a.dueDate)?.getTime() || 0) - (toDate(b.dueDate)?.getTime() || 0))
})

const upcomingInstallments = computed<InstallmentItem[]>(() => {
  const today = new Date()
  today.setHours(0, 0, 0, 0)

  return appointmentsSorted.value
    .filter((appointment) => {
      const dueDate = toDate(appointment.start_time)
      if (!dueDate) return false
      return (
        isBillableAppointment(appointment) &&
        !paidAppointmentIds.value.has(appointment.id) &&
        dueDate.getTime() >= today.getTime()
      )
    })
    .sort((a, b) => (toDate(a.start_time)?.getTime() || 0) - (toDate(b.start_time)?.getTime() || 0))
    .slice(0, 3)
    .map((appointment) => {
      const resolved = resolveInstallmentAmount(appointment)
      return {
        id: appointment.id,
        dueDate: appointment.start_time,
        amount: resolved.amount,
        estimated: resolved.estimated,
      }
    })
})

const totalPaidAmount = computed(() => {
  return paymentsSorted.value.reduce((sum, payment) => sum + Number(payment.amount || 0), 0)
})

const totalOverdueAmount = computed(() => {
  return overdueInstallments.value.reduce((sum, installment) => sum + Number(installment.amount || 0), 0)
})

const totalUpcomingAmount = computed(() => {
  return upcomingInstallments.value.reduce((sum, installment) => sum + Number(installment.amount || 0), 0)
})

const estimatedOpenAmount = computed(() => totalOverdueAmount.value + totalUpcomingAmount.value)

const patientDisplayName = computed(() => {
  const fromStatement = String(statement.value?.patient?.name || '').trim()
  if (fromStatement) return fromStatement
  const option = patientOptions.value.find((item) => item.id === patientId.value.trim())
  return option?.name || 'Paciente'
})

const generateTextFile = (filename: string, lines: string[]) => {
  const file = new Blob([lines.join('\n')], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(file)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  anchor.click()
  URL.revokeObjectURL(url)
}

const openOrMockDownload = (url: string | undefined, fallbackFilename: string, fallbackLines: string[]) => {
  const normalizedUrl = String(url || '').trim()
  if (normalizedUrl) {
    window.open(normalizedUrl, '_blank', 'noopener,noreferrer')
    return
  }
  generateTextFile(fallbackFilename, fallbackLines)
}

const downloadPaymentReceipt = (payment: StatementPayment) => {
  openOrMockDownload(
    payment.payment_proof_url,
    `comprovante_${payment.id}.txt`,
    [
      'COMPROVANTE DE PAGAMENTO (MOCK)',
      `Paciente: ${patientDisplayName.value}`,
      `Pagamento: ${payment.description || 'Pagamento de sessao'}`,
      `Data: ${formatDate(payment.date)}`,
      `Valor: ${formatCurrency(Number(payment.amount || 0))}`,
      'Status: Pago',
      'Observacao: arquivo gerado em modo mock ate integracao de gateway.',
    ],
  )
  toast.success('Comprovante baixado.')
}

const downloadInvoice = (payment: StatementPayment) => {
  openOrMockDownload(
    payment.invoice_url,
    `nota_fiscal_${payment.id}.txt`,
    [
      'NOTA FISCAL (MOCK)',
      `Paciente: ${patientDisplayName.value}`,
      `Servico: ${payment.description || 'Atendimento psicologico'}`,
      `Data: ${formatDate(payment.date)}`,
      `Valor: ${formatCurrency(Number(payment.amount || 0))}`,
      'Observacao: emissao automatica real sera conectada via API fiscal.',
    ],
  )
  toast.success('Nota fiscal baixada.')
}

const downloadAnnualSettlement = () => {
  const year = Number(selectedTaxYear.value || 0)
  generateTextFile(`termo_quitacao_${year}.txt`, [
    `TERMO DE QUITACAO - ANO ${year} (MOCK)`,
    `Paciente: ${patientDisplayName.value}`,
    `Total quitado no ano: ${formatCurrency(totalPaidAmount.value)}`,
    'Observacao: documento provisiorio para validacao de UX.',
  ])
  toast.success('Termo de quitacao baixado.')
}

const downloadAnnualPaymentProof = () => {
  const year = Number(selectedTaxYear.value || 0)
  generateTextFile(`comprovante_anual_pagamentos_${year}.txt`, [
    `COMPROVANTE ANUAL DE PAGAMENTOS - ${year} (MOCK)`,
    `Paciente: ${patientDisplayName.value}`,
    `Total pago no ano (estimado): ${formatCurrency(totalPaidAmount.value)}`,
    `Quantidade de pagamentos listados: ${paymentsSorted.value.length}`,
  ])
  toast.success('Comprovante anual baixado.')
}

const requestTaxReport = () => {
  if (taxPayerMode.value === 'dependent') {
    if (!taxPayerName.value.trim() || !taxPayerCpf.value.trim()) {
      toast.error('Informe nome e CPF do pagante responsavel.')
      return
    }
  }

  const holderName = invoiceHolderName.value.trim() || (taxPayerMode.value === 'self' ? patientDisplayName.value : taxPayerName.value.trim())
  const holderCpf = invoiceHolderCpf.value.trim() || (taxPayerMode.value === 'self' ? (statement.value?.patient?.cpf || 'nao informado') : taxPayerCpf.value.trim())

  generateTextFile(`relatorio_ir_${selectedTaxYear.value}.txt`, [
    `RELATORIO IMPOSTO DE RENDA - ${selectedTaxYear.value} (MOCK)`,
    `Paciente atendido: ${patientDisplayName.value}`,
    `Pagante declarado: ${taxPayerMode.value === 'self' ? patientDisplayName.value : taxPayerName.value.trim()}`,
    `CPF do pagante: ${taxPayerMode.value === 'self' ? (statement.value?.patient?.cpf || 'nao informado') : taxPayerCpf.value.trim()}`,
    `Emitir notas fiscais em nome de: ${holderName}`,
    `CPF/CNPJ para NF: ${holderCpf || 'nao informado'}`,
    `Total pago considerado: ${formatCurrency(totalPaidAmount.value)}`,
    'Observacao: solicitacao e emissao ainda em modo mock ate integracao fiscal/pagamentos.',
  ])

  toast.success('Relatorio IR solicitado e baixado (mock).')
}

const requestOverduePayment = (installment: InstallmentItem) => {
  toast.success(`Pagamento da parcela ${formatDate(installment.dueDate)} em modo mock.`)
}

const requestInstallmentNegotiation = (installment: InstallmentItem) => {
  toast.success(`Negociacao da parcela ${formatDate(installment.dueDate)} em modo mock.`)
}

const scheduleReminder = (installment: InstallmentItem) => {
  toast.success(`Lembrete da parcela ${formatDate(installment.dueDate)} registrado (mock).`)
}

const enableRecurringPayment = () => {
  toast.success('Pagamento recorrente configurado em modo mock.')
}

const fetchPatients = async () => {
  try {
    isLoadingPatients.value = true
    const list = (await api.get('/patients')) as Array<{ id?: string; name?: string; cpf?: string; email?: string; phone?: string }>
    patientOptions.value = list
      .map((item) => ({
        id: String(item.id || '').trim(),
        name: String(item.name || '').trim(),
        cpf: item.cpf || '',
        email: item.email || '',
        phone: item.phone || '',
      }))
      .filter((item) => item.id && item.name)
      .sort((a, b) => a.name.localeCompare(b.name, 'pt-BR'))
  } catch (error: any) {
    contextError.value = error?.message || 'Nao foi possivel carregar os dados do paciente.'
  } finally {
    isLoadingPatients.value = false
  }
}

const resolvePatientContext = (options: PatientOption[]) => {
  const queryId = parseQueryPatientId()
  if (queryId && options.some((item) => item.id === queryId)) return queryId

  const storedId = readStoredPatientId()
  if (storedId && options.some((item) => item.id === storedId)) return storedId

  const currentEmail = normalizeEmail(user.value?.email)
  if (currentEmail) {
    const byEmail = options.find((item) => normalizeEmail(item.email) === currentEmail)
    if (byEmail?.id) return byEmail.id
  }

  const currentPhone = onlyDigits(String(user.value?.phoneNumber || ''))
  if (currentPhone) {
    const byPhone = options.find((item) => {
      const patientPhone = onlyDigits(String(item.phone || ''))
      return !!patientPhone && (patientPhone === currentPhone || patientPhone.endsWith(currentPhone) || currentPhone.endsWith(patientPhone))
    })
    if (byPhone?.id) return byPhone.id
  }

  if (options.length === 1) return options[0].id

  if (options.length > 0 && isPreviewMode.value) {
    contextNotice.value = 'Modo previa: paciente selecionado automaticamente para teste da jornada.'
    return options[0].id
  }

  return ''
}

const loadStatement = async () => {
  const id = patientId.value.trim()
  if (!id) {
    statement.value = null
    contextError.value = 'Nao foi possivel identificar seu perfil de paciente para carregar o financeiro.'
    return
  }
  try {
    isLoadingStatement.value = true
    contextError.value = ''
    statement.value = await api.get(`/finance/patient-statement/${id}`)
  } catch (error: any) {
    statement.value = null
    contextError.value = error?.message || 'Nao foi possivel carregar o extrato financeiro do paciente.'
  } finally {
    isLoadingStatement.value = false
  }
}

onMounted(async () => {
  contextNotice.value = ''
  contextError.value = ''

  await fetchPatients()

  const resolvedPatientId = resolvePatientContext(patientOptions.value)
  if (!resolvedPatientId) {
    if (!contextError.value) contextError.value = 'Nao encontramos um paciente vinculado ao usuario atual.'
    return
  }

  patientId.value = resolvedPatientId
  persistPatientContext(resolvedPatientId)
  await loadStatement()
})
</script>

<template>
  <div class="app-page">
    <header class="animate-fade-in-up">
      <h2 class="app-title">Financeiro do Paciente</h2>
      <p class="app-subtitle">
        Extrato, parcelas e documentos fiscais em uma tela simples para autoatendimento.
      </p>
    </header>

    <Card class="app-card">
      <CardHeader class="pb-3">
        <CardTitle class="text-xl text-slate-900">Meu extrato financeiro</CardTitle>
        <CardDescription>
          Seus dados financeiros sao carregados automaticamente.
        </CardDescription>
      </CardHeader>
      <CardContent class="space-y-4">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 rounded-2xl border border-slate-100 bg-slate-50 p-4">
          <div>
            <p class="text-xs font-black uppercase tracking-wider text-slate-500">Paciente</p>
            <p class="text-sm font-semibold text-slate-900">{{ patientDisplayName }}</p>
            <p class="text-xs text-slate-500 mt-1">ID interno: {{ patientId || 'nao identificado' }}</p>
          </div>
          <Button class="rounded-full bg-slate-900 text-white" :disabled="isLoadingStatement || isLoadingPatients" @click="loadStatement">
            <RefreshCcw class="w-4 h-4 mr-2" />
            Atualizar extrato
          </Button>
        </div>

        <div v-if="contextNotice" class="rounded-2xl border border-sky-100 bg-sky-50 px-4 py-3 text-xs text-sky-800">
          {{ contextNotice }}
        </div>

        <div v-if="contextError" class="rounded-2xl border border-amber-100 bg-amber-50 px-4 py-3 text-xs text-amber-800">
          {{ contextError }}
        </div>
      </CardContent>
    </Card>

    <Card v-if="isLoadingStatement || isLoadingPatients" class="app-card">
      <CardContent class="py-12 text-center text-slate-500">
        <Spinner class="w-7 h-7 mx-auto mb-3" />
        Carregando dados financeiros...
      </CardContent>
    </Card>

    <template v-else-if="statement">
      <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        <Card class="app-card !rounded-2xl bg-emerald-50/70">
          <CardHeader class="pb-2">
            <CardDescription>Total pago</CardDescription>
            <CardTitle class="text-2xl text-emerald-700">{{ formatCurrency(totalPaidAmount) }}</CardTitle>
          </CardHeader>
        </Card>
        <Card class="app-card !rounded-2xl bg-red-50/70">
          <CardHeader class="pb-2">
            <CardDescription>Parcelas vencidas</CardDescription>
            <CardTitle class="text-2xl text-red-700">{{ formatCurrency(totalOverdueAmount) }}</CardTitle>
          </CardHeader>
        </Card>
        <Card class="app-card !rounded-2xl bg-sky-50/70">
          <CardHeader class="pb-2">
            <CardDescription>Proximas parcelas (3)</CardDescription>
            <CardTitle class="text-2xl text-sky-700">{{ formatCurrency(totalUpcomingAmount) }}</CardTitle>
          </CardHeader>
        </Card>
        <Card class="app-card !rounded-2xl bg-amber-50/70">
          <CardHeader class="pb-2">
            <CardDescription>Saldo estimado em aberto</CardDescription>
            <CardTitle class="text-2xl text-amber-700">{{ formatCurrency(estimatedOpenAmount) }}</CardTitle>
          </CardHeader>
        </Card>
      </div>

      <Card class="app-card">
        <CardHeader class="pb-3">
          <CardTitle class="text-xl text-slate-900 flex items-center gap-2">
            <CreditCard class="w-5 h-5 text-slate-500" />
            Pagamentos ja realizados
          </CardTitle>
          <CardDescription>
            {{ patientDisplayName }} - CPF {{ statement.patient.cpf || 'nao informado' }}
          </CardDescription>
        </CardHeader>
        <CardContent class="space-y-3">
          <div
            v-for="payment in paymentsSorted"
            :key="payment.id"
            class="rounded-2xl border border-slate-100 bg-slate-50 p-4 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between"
          >
            <div>
              <p class="text-sm font-semibold text-slate-900">{{ payment.description || 'Pagamento de sessao' }}</p>
              <p class="text-xs text-slate-500 mt-1">{{ formatDate(payment.date) }}</p>
              <Badge :class="`mt-2 border ${resolveStatusClass(resolveStatusLabel(payment.status))}`" variant="outline">
                {{ resolveStatusLabel(payment.status) }}
              </Badge>
            </div>
            <div class="flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-4">
              <p class="text-sm font-bold text-emerald-700 min-w-[120px] text-left sm:text-right">
                {{ formatCurrency(Number(payment.amount || 0)) }}
              </p>
              <Button variant="outline" class="rounded-full h-8 text-xs" @click="downloadPaymentReceipt(payment)">
                <Download class="w-3.5 h-3.5 mr-1.5" />
                Comprovante
              </Button>
              <Button variant="outline" class="rounded-full h-8 text-xs" @click="downloadInvoice(payment)">
                <FileText class="w-3.5 h-3.5 mr-1.5" />
                Nota fiscal
              </Button>
            </div>
          </div>

          <div v-if="paymentsSorted.length === 0" class="py-10 text-center text-slate-500">
            Nenhum pagamento encontrado neste extrato.
          </div>
        </CardContent>
      </Card>

      <div class="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <Card class="app-card">
          <CardHeader class="pb-3">
            <CardTitle class="text-xl text-slate-900 flex items-center gap-2">
              <AlertCircle class="w-5 h-5 text-red-500" />
              Parcelas vencidas
            </CardTitle>
            <CardDescription class="flex flex-wrap gap-2 items-center">
              Clique para pagar ou negociar. Fluxo em gateway de pagamento ainda mockado.
              <Badge variant="destructive">Pagamento e negociacao: MOCK</Badge>
            </CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div
              v-for="installment in overdueInstallments"
              :key="installment.id"
              class="rounded-2xl border border-red-100 bg-red-50/70 p-4 flex flex-col gap-3"
            >
              <div class="flex justify-between items-center gap-3">
                <div>
                  <p class="text-sm font-semibold text-slate-900">Vencimento {{ formatDate(installment.dueDate) }}</p>
                  <p class="text-xs text-slate-500">Parcela de atendimento</p>
                </div>
                <p class="text-sm font-black text-red-700">{{ formatCurrency(installment.amount) }}</p>
              </div>
              <div class="flex flex-wrap gap-2">
                <Button class="rounded-full h-8 text-xs bg-slate-900 text-white" @click="requestOverduePayment(installment)">
                  Pagar parcela (mock)
                </Button>
                <Button variant="outline" class="rounded-full h-8 text-xs" @click="requestInstallmentNegotiation(installment)">
                  Negociar (mock)
                </Button>
              </div>
            </div>

            <div v-if="overdueInstallments.length === 0" class="py-10 text-center text-slate-500">
              Nenhuma parcela vencida no momento.
            </div>
          </CardContent>
        </Card>

        <Card class="app-card">
          <CardHeader class="pb-3">
            <CardTitle class="text-xl text-slate-900">Proximas parcelas</CardTitle>
            <CardDescription class="flex flex-wrap gap-2 items-center">
              Ate 3 parcelas futuras com valor estimado para previsao financeira.
              <Badge variant="secondary">Notificacao e recorrencia: MOCK</Badge>
            </CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div
              v-for="installment in upcomingInstallments"
              :key="installment.id"
              class="rounded-2xl border border-slate-100 bg-slate-50 p-4 flex flex-col gap-3"
            >
              <div class="flex justify-between items-center gap-3">
                <div>
                  <p class="text-sm font-semibold text-slate-900">Vencimento {{ formatDate(installment.dueDate) }}</p>
                  <p class="text-xs text-slate-500">
                    {{ installment.estimated ? 'Valor estimado com base no historico' : 'Valor definido no agendamento' }}
                  </p>
                </div>
                <p class="text-sm font-black text-slate-800">{{ formatCurrency(installment.amount) }}</p>
              </div>
              <div class="flex flex-wrap gap-2">
                <Button variant="outline" class="rounded-full h-8 text-xs" @click="scheduleReminder(installment)">
                  Lembrete (mock)
                </Button>
                <Button variant="outline" class="rounded-full h-8 text-xs" @click="enableRecurringPayment">
                  Recorrencia (mock)
                </Button>
              </div>
            </div>

            <div v-if="upcomingInstallments.length === 0" class="py-10 text-center text-slate-500">
              Sem parcelas futuras para previsao.
            </div>
          </CardContent>
        </Card>
      </div>

      <Card class="app-card">
        <CardHeader class="pb-3">
          <CardTitle class="text-xl text-slate-900">Documentos e imposto de renda</CardTitle>
          <CardDescription>
            Download de documentos financeiros e solicitacao de emissao fiscal em nome de responsavel.
          </CardDescription>
        </CardHeader>
        <CardContent class="grid grid-cols-1 xl:grid-cols-2 gap-5">
          <div class="rounded-2xl border border-slate-100 bg-slate-50 p-4 space-y-3">
            <p class="text-sm font-semibold text-slate-900">Documentos anuais</p>
            <div class="space-y-2">
              <Label>Ano base</Label>
              <Input v-model="selectedTaxYear" class="app-input" type="number" min="2020" step="1" />
            </div>
            <div class="flex flex-col sm:flex-row gap-2">
              <Button variant="outline" class="rounded-full text-xs" @click="downloadAnnualSettlement">
                <Check class="w-3.5 h-3.5 mr-1.5" />
                Termo de quitacao
              </Button>
              <Button variant="outline" class="rounded-full text-xs" @click="downloadAnnualPaymentProof">
                <Download class="w-3.5 h-3.5 mr-1.5" />
                Comprovante anual
              </Button>
            </div>
            <p class="text-xs text-slate-500">
              No extrato acima, cada pagamento ja possui botao para baixar comprovante e nota fiscal.
            </p>
          </div>

          <div class="rounded-2xl border border-slate-100 bg-slate-50 p-4 space-y-3">
            <p class="text-sm font-semibold text-slate-900">Solicitacao para IR e emissao de NFs</p>

            <div class="space-y-2">
              <Label>Quem e o pagante?</Label>
              <select v-model="taxPayerMode" class="app-input w-full px-3 text-sm text-slate-700">
                <option value="self">O proprio paciente</option>
                <option value="dependent">Responsavel/dependente</option>
              </select>
            </div>

            <div v-if="taxPayerMode === 'dependent'" class="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <div class="space-y-2">
                <Label>Nome do pagante</Label>
                <Input v-model="taxPayerName" class="app-input" placeholder="Nome do responsavel" />
              </div>
              <div class="space-y-2">
                <Label>CPF do pagante</Label>
                <Input v-model="taxPayerCpf" class="app-input" placeholder="000.000.000-00" />
              </div>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <div class="space-y-2">
                <Label>Emitir nota fiscal em nome de</Label>
                <Input v-model="invoiceHolderName" class="app-input" placeholder="Nome para emissao da NF" />
              </div>
              <div class="space-y-2">
                <Label>CPF/CNPJ para NF</Label>
                <Input v-model="invoiceHolderCpf" class="app-input" placeholder="Documento fiscal" />
              </div>
            </div>

            <Button class="rounded-full bg-slate-900 text-white text-xs" @click="requestTaxReport">
              <FileText class="w-3.5 h-3.5 mr-1.5" />
              Solicitar relatorio IR e emissao (mock)
            </Button>
          </div>
        </CardContent>
      </Card>
    </template>

    <Card v-else class="app-card">
      <CardContent class="py-10 text-center text-slate-500">
        <Wallet class="w-8 h-8 mx-auto mb-3 text-slate-400" />
        {{ contextError || 'Nao foi possivel carregar o extrato financeiro.' }}
      </CardContent>
    </Card>
  </div>
</template>
