<script setup lang="ts">
import { ref, onMounted, computed, watch } from 'vue'
import { api } from '../services/api'
import { usePerspective } from '@/composables/usePerspective'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Trash2, AlertCircle, TrendingUp, Download, Calculator, FileText, Briefcase, User, Check, X, Plus } from 'lucide-vue-next'
import { Spinner } from '@/components/ui/spinner'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { toast } from '@/components/ui/sonner'
import OwnerFinanceDashboard from '@/components/finance/OwnerFinanceDashboard.vue'
import PatientFinanceDashboard from '@/components/finance/PatientFinanceDashboard.vue'
import AccountantDashboard from '@/views/AccountantDashboard.vue'

const { perspective, isActualOwner } = usePerspective()
const isOwnerFinance = computed(() => perspective.value === 'owner' && isActualOwner.value)
const isAccountantFinance = computed(() => perspective.value === 'accountant')
const isPatientFinance = computed(() => perspective.value === 'patient')
const isPsychologistFinance = computed(
  () => !isOwnerFinance.value && !isAccountantFinance.value && !isPatientFinance.value
)

const dashboardData = ref<any>(null)
const isLoading = ref(true)
type ExpenseType = 'fixo' | 'percentual'
type ExpenseRecurrence = 'mensal' | 'bimestral' | 'trimestral' | 'semestral' | 'anual'
type PercentageBase = 'faturamento' | 'lucro_bruto' | 'lucro_liquido'

type RecurringExpenseDTO = {
  id?: string
  preset_key?: string | null
  description: string
  recurrence: ExpenseRecurrence
  due_day?: number
  type: ExpenseType
  amount: number
  percentage: number
  percentage_base: PercentageBase
}

type RecurringExpenseRow = {
  key: string
  serverId?: string
  isNew: boolean
  original: RecurringExpenseDTO
  draft: RecurringExpenseDTO
  valueValidFrom: string
  originalValueValidFrom: string
  isSaving: boolean
}

type MockPaymentTransaction = {
  id: string
  flow_type: string
  status: string
  amount: number
  net_amount: number
  platform_fee_amount: number
  created_at?: string
  description?: string
  security?: {
    chain_hash?: string
  }
  integrity?: {
    ok?: boolean
  }
  payer?: {
    entity_type?: string
    display_name?: string
  }
  payee?: {
    entity_type?: string
    display_name?: string
  }
}

const DEFAULT_RECURRING_EXPENSE_TEMPLATES: RecurringExpenseDTO[] = [
  {
    preset_key: 'room_rent',
    description: 'Aluguel da sala',
    recurrence: 'mensal',
    type: 'fixo',
    amount: 0,
    percentage: 0,
    percentage_base: 'faturamento',
  },
  {
    preset_key: 'accountant',
    description: 'Contador',
    recurrence: 'mensal',
    type: 'fixo',
    amount: 0,
    percentage: 0,
    percentage_base: 'faturamento',
  },
  {
    preset_key: 'taxes',
    description: 'Impostos',
    recurrence: 'mensal',
    type: 'percentual',
    amount: 0,
    percentage: 0,
    percentage_base: 'faturamento',
  },
  {
    preset_key: 'internet',
    description: 'Internet',
    recurrence: 'mensal',
    type: 'fixo',
    amount: 0,
    percentage: 0,
    percentage_base: 'faturamento',
  },
  {
    preset_key: 'software',
    description: 'Softwares/Plataformas',
    recurrence: 'mensal',
    type: 'fixo',
    amount: 0,
    percentage: 0,
    percentage_base: 'faturamento',
  },
  {
    preset_key: 'bank_fees',
    description: 'Taxas bancárias / meios de pagamento',
    recurrence: 'mensal',
    type: 'percentual',
    amount: 0,
    percentage: 0,
    percentage_base: 'faturamento',
  },
]

const recurringExpenseRows = ref<RecurringExpenseRow[]>([])
const pendingSessions = ref<any[]>([])
const patientBalances = ref<any[]>([])
const mockTransactions = ref<MockPaymentTransaction[]>([])
const mockPaymentNotice = ref('Sistema de pagamento em fase de teste.')
const activeTab = ref('overview')

const isSubmittingRecord = ref(false)
const isExporting = ref(false)
const deletingId = ref<string | null>(null)
const markingPaidId = ref<string | null>(null)
const isLoadingExpenses = ref(true)
const fieldErrors = ref<Record<string, string>>({})
const setFieldError = (rowKey: string, message: string) => { fieldErrors.value[rowKey] = message }
const clearFieldError = (rowKey: string) => { delete fieldErrors.value[rowKey] }

const STATUS = {
  PAID: 'pago',
  CANCELED: 'canceled'
} as const

const exportDate = ref({
  month: new Date().getMonth() + 1,
  year: new Date().getFullYear()
})

const newRecord = ref({
  description: '',
  amount: 0,
  type: 'receita',
  date: new Date().toISOString().split('T')[0]
})

const todayISO = () => new Date().toISOString().slice(0, 10)

const toInputDate = (value: unknown): string => {
  if (!value) return ''
  const text = String(value)
  if (/^\d{4}-\d{2}-\d{2}/.test(text)) return text.slice(0, 10)
  const parsed = new Date(text)
  if (Number.isNaN(parsed.getTime())) return ''
  return parsed.toISOString().slice(0, 10)
}

type ResolvedHistoryPoint = {
  inputDate: string
  sortDate: number
  value: number
  index: number
}

const RECURRENCE_MONTHS: Record<string, number> = {
  mensal: 1,
  bimestral: 2,
  trimestral: 3,
  semestral: 6,
  anual: 12,
}

const endOfMonthFromMonthsAgo = (monthsAgo: number): Date => {
  const date = new Date()
  date.setDate(1)
  date.setMonth(date.getMonth() - monthsAgo + 1, 0)
  date.setHours(23, 59, 59, 999)
  return date
}

const effectiveHistoryValueAt = (history: any, fallback: number, asOf: Date): number => {
  const points = Array.isArray(history) ? history : []
  let hasAnyValidPoint = false
  let selectedTime = Number.NEGATIVE_INFINITY
  let selectedValue = 0

  for (const point of points) {
    const pointDate = toInputDate(point?.valid_from)
    const pointValue = Number(point?.value)
    if (!pointDate || Number.isNaN(pointValue)) continue

    hasAnyValidPoint = true
    const pointTime = new Date(`${pointDate}T00:00:00`).getTime()
    if (Number.isNaN(pointTime) || pointTime > asOf.getTime()) continue
    if (pointTime >= selectedTime) {
      selectedTime = pointTime
      selectedValue = pointValue
    }
  }

  if (selectedTime !== Number.NEGATIVE_INFINITY) return selectedValue
  if (hasAnyValidPoint) return 0
  return Number(fallback || 0)
}

const estimateRecurringExpenseTotalAt = (expenses: any[], revenueMonthly: number, asOf: Date): number => {
  let fixedMonthly = 0
  let pctOnRevenue = 0
  let pctOnGross = 0
  let pctOnNet = 0

  for (const expense of expenses || []) {
    const type = String(expense?.type || 'fixo').toLowerCase()
    if (type === 'fixo') {
      const recurrenceKey = String(expense?.recurrence || 'mensal').toLowerCase()
      const months = RECURRENCE_MONTHS[recurrenceKey] || 1
      const amount = effectiveHistoryValueAt(expense?.amount_history, Number(expense?.amount ?? 0), asOf)
      const monthlyValue = Number(amount) / (months > 0 ? months : 1)
      if (monthlyValue > 0) fixedMonthly += monthlyValue
      continue
    }

    if (type !== 'percentual') continue

    const pct = effectiveHistoryValueAt(expense?.percentage_history, Number(expense?.percentage ?? 0), asOf) / 100
    if (pct <= 0) continue

    const base = String(expense?.percentage_base || 'faturamento').toLowerCase()
    if (base === 'lucro_liquido') pctOnNet += pct
    else if (base === 'lucro_bruto') pctOnGross += pct
    else pctOnRevenue += pct
  }

  const grossProfit = Math.max(0, Number(revenueMonthly || 0) - fixedMonthly)
  const expenseRevenue = Number(revenueMonthly || 0) * pctOnRevenue
  const expenseGross = grossProfit * pctOnGross
  const denominator = 1 + pctOnNet
  const netProfit = Math.max(0, denominator > 0 ? (Number(revenueMonthly || 0) - fixedMonthly - expenseRevenue - expenseGross) / denominator : 0)
  const expenseNet = netProfit * pctOnNet
  return fixedMonthly + expenseRevenue + expenseGross + expenseNet
}

const applyDashboardRecurringFallback = (serverExpenses: any[]) => {
  const currentDashboard = dashboardData.value
  if (!currentDashboard || !Array.isArray(serverExpenses) || serverExpenses.length === 0) return

  const forecastRevenue = Number(currentDashboard?.forecast?.revenue ?? 0)
  const forecastExpense = Number(currentDashboard?.forecast?.expense ?? 0)
  const localForecastRecurring = estimateRecurringExpenseTotalAt(serverExpenses, forecastRevenue, endOfMonthFromMonthsAgo(0))

  if (currentDashboard?.forecast && forecastExpense <= 0 && localForecastRecurring > 0) {
    currentDashboard.forecast.expense = localForecastRecurring
    currentDashboard.forecast.balance = forecastRevenue - localForecastRecurring
  }

  const trend = Array.isArray(currentDashboard?.trend) ? currentDashboard.trend : []
  if (trend.length === 0 && localForecastRecurring > 0) {
    currentDashboard.trend = Array.from({ length: 6 }, (_, index) => {
      const monthsAgo = 5 - index
      const asOf = endOfMonthFromMonthsAgo(monthsAgo)
      const recurringExpense = estimateRecurringExpenseTotalAt(serverExpenses, 0, asOf)
      const monthLabel = asOf
        .toLocaleDateString('pt-BR', { month: 'short' })
        .replace('.', '')
        .trim()
        .slice(0, 3)
      return {
        month: monthLabel,
        revenue: 0,
        expense_records: 0,
        expense_recurring_estimated: recurringExpense,
        expense: recurringExpense,
      }
    })
    return
  }

  if (trend.length > 0) {
    currentDashboard.trend = trend.map((item: any, index: number) => {
      const currentExpense = Number(item?.expense ?? 0)
      if (currentExpense > 0) return item

      const monthsAgo = trend.length - 1 - index
      const asOf = endOfMonthFromMonthsAgo(monthsAgo)
      const localRecurring = estimateRecurringExpenseTotalAt(serverExpenses, Number(item?.revenue ?? 0), asOf)
      if (localRecurring <= 0) return item

      const expenseRecordsRaw = Number(item?.expense_records ?? 0)
      const expenseRecords = Number.isFinite(expenseRecordsRaw) ? Math.max(0, expenseRecordsRaw) : 0

      return {
        ...item,
        expense_records: expenseRecords,
        expense_recurring_estimated: localRecurring,
        expense: expenseRecords + localRecurring,
      }
    })
  }
}

const resolveLatestHistoryPoint = (raw: any, type: ExpenseType): ResolvedHistoryPoint | null => {
  const history = type === 'fixo' ? raw?.amount_history : raw?.percentage_history
  const points = Array.isArray(history) ? history : []
  const normalized = points
    .map((point: any, index: number) => {
      const normalizedDate = toInputDate(point?.valid_from)
      const rawValue = Number(point?.value)
      return {
        inputDate: normalizedDate,
        sortDate: normalizedDate ? new Date(`${normalizedDate}T00:00:00`).getTime() : Number.NaN,
        value: Number.isFinite(rawValue) ? rawValue : 0,
        index,
      }
    })
    .filter((point: ResolvedHistoryPoint) => point.inputDate && !Number.isNaN(point.sortDate))
    .sort((a: ResolvedHistoryPoint, b: ResolvedHistoryPoint) => a.sortDate - b.sortDate || a.index - b.index)
  if (normalized.length === 0) return null
  const latest = normalized[normalized.length - 1]
  return latest ?? null
}

const resolveCurrentValidFrom = (raw: any, type: ExpenseType): string => {
  const latest = resolveLatestHistoryPoint(raw, type)
  if (latest) return latest.inputDate
  return toInputDate(raw?.created_at)
}

const resolveCurrentValue = (raw: any, type: ExpenseType): number => {
  const latest = resolveLatestHistoryPoint(raw, type)
  if (latest) return Number(latest.value || 0)
  if (type === 'fixo') return Number(raw?.amount ?? 0)
  return Number(raw?.percentage ?? 0)
}

const isFutureValidFrom = (inputDate: string): boolean => {
  if (!inputDate) return false
  return inputDate > todayISO()
}

const formatShortPtDate = (inputDate: string): string => {
  const [, month, day] = (inputDate || '').split('-')
  if (!month || !day) return ''
  return `${day}/${month}`
}

const normalizeExpense = (e: any): RecurringExpenseDTO => {
  const type = (e.type || 'fixo') as ExpenseType
  const resolvedValue = resolveCurrentValue(e, type)
  return {
    id: e.id,
    preset_key: e.preset_key ?? null,
    description: e.description ?? '',
    recurrence: ((e.recurrence ?? 'mensal') as ExpenseRecurrence) || 'mensal',
    due_day: e.due_day === null || e.due_day === undefined ? undefined : Number(e.due_day),
    type,
    amount: type === 'fixo' ? resolvedValue : Number(e.amount ?? 0),
    percentage: type === 'percentual' ? resolvedValue : Number(e.percentage ?? 0),
    percentage_base: ((e.percentage_base ?? 'faturamento') as PercentageBase) || 'faturamento',
  }
}

const cloneExpense = (e: RecurringExpenseDTO): RecurringExpenseDTO => structuredClone(e)

const makeRow = (dto: RecurringExpenseDTO, opts: { isNew: boolean; key?: string }, currentValidFrom = ''): RecurringExpenseRow => {
  const draft = cloneExpense(dto)
  const original = cloneExpense(dto)
  return {
    key: opts.key ?? dto.id ?? `tmp-${Math.random().toString(16).slice(2)}`,
    serverId: opts.isNew ? undefined : dto.id,
    isNew: opts.isNew,
    original,
    draft,
    valueValidFrom: currentValidFrom,
    originalValueValidFrom: currentValidFrom,
    isSaving: false,
  }
}

const mergeDefaults = (rows: RecurringExpenseRow[]) => {
  const normalizeKey = (s: string) => (s || '').trim().toLowerCase()
  const existingDescriptions = new Set(rows.map(r => normalizeKey(r.draft.description)))
  const existingPresetKeys = new Set(rows.map(r => r.draft.preset_key).filter(Boolean) as string[])

  for (const t of DEFAULT_RECURRING_EXPENSE_TEMPLATES) {
    const descKey = normalizeKey(t.description)
    if (existingDescriptions.has(descKey)) continue
    if (t.preset_key && existingPresetKeys.has(t.preset_key)) continue
    rows.push(makeRow(t, { isNew: true, key: `tpl-${t.preset_key || descKey}` }))
  }
}

const hasValueChange = (row: RecurringExpenseRow) => {
  if (row.draft.type === 'fixo') return Number(row.draft.amount) !== Number(row.original.amount)
  return Number(row.draft.percentage) !== Number(row.original.percentage)
}

const hasAnyChange = (row: RecurringExpenseRow) => {
  if (row.isNew) return true
  return (
    row.draft.description !== row.original.description ||
    row.draft.recurrence !== row.original.recurrence ||
    Number(row.draft.due_day ?? 0) !== Number(row.original.due_day ?? 0) ||
    row.draft.type !== row.original.type ||
    row.draft.amount !== row.original.amount ||
    Number(row.draft.percentage) !== Number(row.original.percentage) ||
    row.draft.percentage_base !== row.original.percentage_base ||
    row.valueValidFrom !== row.originalValueValidFrom
  )
}

const ensureValidFromIfNeeded = (row: RecurringExpenseRow) => {
  if (hasValueChange(row) && !row.valueValidFrom) row.valueValidFrom = todayISO()
}

const onExpenseTypeChange = (row: RecurringExpenseRow) => {
  if (row.draft.type === 'fixo') {
    row.draft.percentage = 0
    row.draft.percentage_base = row.draft.percentage_base || 'faturamento'
  } else {
    row.draft.amount = 0
    row.draft.percentage = Number(row.draft.percentage ?? 0)
    row.draft.percentage_base = row.draft.percentage_base || 'faturamento'
  }
  ensureValidFromIfNeeded(row)
}

const addBlankExpenseRow = () => {
  recurringExpenseRows.value.unshift(
    makeRow(
      {
        description: '',
        recurrence: 'mensal',
        type: 'fixo',
        amount: 0,
        percentage: 0,
        percentage_base: 'faturamento',
      },
      { isNew: true },
    ),
  )
}

const cancelExpenseRowEdits = (row: RecurringExpenseRow) => {
  if (row.isNew && !row.serverId) {
    recurringExpenseRows.value = recurringExpenseRows.value.filter(r => r.key !== row.key)
    return
  }
  row.draft = cloneExpense(row.original)
  row.valueValidFrom = row.originalValueValidFrom
}

const deleteExpenseRow = async (row: RecurringExpenseRow) => {
  if (row.isNew && !row.serverId) {
    recurringExpenseRows.value = recurringExpenseRows.value.filter(r => r.key !== row.key)
    return
  }
  if (!row.serverId) return
  if (!confirm('Tem certeza que deseja excluir esta despesa recorrente?')) return
  try {
    deletingId.value = row.serverId
    await api.delete(`/finance/recurring-expenses/${row.serverId}`)
    await fetchDashboard()
  } catch (error) {
    console.error('Failed to delete expense:', error)
  } finally {
    deletingId.value = null
  }
}

const saveExpenseRow = async (row: RecurringExpenseRow) => {
  if (!row.draft.description?.trim()) return
  const valueChanged = hasValueChange(row)
  const validFromChanged = row.valueValidFrom !== row.originalValueValidFrom
  if ((valueChanged || validFromChanged) && !row.valueValidFrom) return

  const payloadForCreate: any = {
    description: row.draft.description,
    preset_key: row.draft.preset_key,
    recurrence: row.draft.recurrence,
    due_day: row.draft.due_day === undefined ? null : Number(row.draft.due_day),
    type: row.draft.type,
    percentage_base: row.draft.percentage_base,
    value_valid_from: row.valueValidFrom || undefined,
  }

  if (row.draft.type === 'fixo') {
    payloadForCreate.amount = Number(row.draft.amount || 0)
    payloadForCreate.percentage = 0
  } else {
    payloadForCreate.percentage = Number(row.draft.percentage ?? 0)
    payloadForCreate.amount = 0
  }

  const payloadForUpdate: any = {}
  if (row.draft.description !== row.original.description) payloadForUpdate.description = row.draft.description
  if (row.draft.recurrence !== row.original.recurrence) payloadForUpdate.recurrence = row.draft.recurrence
  if (Number(row.draft.due_day ?? 0) !== Number(row.original.due_day ?? 0)) payloadForUpdate.due_day = row.draft.due_day ?? null
  if (row.draft.type !== row.original.type) payloadForUpdate.type = row.draft.type
  if (row.draft.percentage_base !== row.original.percentage_base) payloadForUpdate.percentage_base = row.draft.percentage_base

  if (row.draft.type === 'fixo') {
    if (Number(row.draft.amount) !== Number(row.original.amount)) {
      payloadForUpdate.amount = Number(row.draft.amount || 0)
      payloadForUpdate.value_valid_from = row.valueValidFrom
    }
  } else {
    if (Number(row.draft.percentage) !== Number(row.original.percentage)) {
      payloadForUpdate.percentage = Number(row.draft.percentage)
      payloadForUpdate.value_valid_from = row.valueValidFrom
    }
  }

  if (!payloadForUpdate.value_valid_from && validFromChanged && row.valueValidFrom) {
    payloadForUpdate.value_valid_from = row.valueValidFrom
  }

  if (!row.isNew && row.serverId && Object.keys(payloadForUpdate).length === 0) return

  try {
    row.isSaving = true
    if (row.isNew && !row.serverId) {
      await api.post('/finance/recurring-expenses', payloadForCreate)
    } else if (row.serverId) {
      await api.put(`/finance/recurring-expenses/${row.serverId}`, payloadForUpdate)
    }
    await fetchDashboard()
  } catch (error) {
    console.error('Failed to save expense:', error)
    toast.error('Erro ao salvar despesa. Tente novamente.')
    setFieldError(row.key, 'Erro ao salvar despesa. Tente novamente.')
  } finally {
    row.isSaving = false
  }
}

const fetchDashboard = async () => {
  try {
    isLoading.value = true
    isLoadingExpenses.value = true
    dashboardData.value = await api.get('/finance/dashboard')
    const serverExpenses = (await api.get('/finance/recurring-expenses')) as any[]
    const mockPaymentsPayload = await api.get('/finance/mock/transactions', { params: { limit: 20 } })
    mockTransactions.value = Array.isArray(mockPaymentsPayload?.transactions) ? mockPaymentsPayload.transactions : []
    mockPaymentNotice.value = String(
      mockPaymentsPayload?.notice || 'Sistema de pagamento em fase de teste.'
    )
    const rows = serverExpenses.map(e => {
      const normalized = normalizeExpense(e)
      return makeRow(normalized, { isNew: false }, resolveCurrentValidFrom(e, normalized.type))
    })
    mergeDefaults(rows)
    recurringExpenseRows.value = rows.sort((a, b) => (a.draft.description || '').localeCompare(b.draft.description || ''))
    applyDashboardRecurringFallback(serverExpenses)
    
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
    if (!error.message?.includes('401')) {
      toast.error('Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
    }
  } finally {
    isLoading.value = false
    isLoadingExpenses.value = false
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

onMounted(() => {
  if (isPsychologistFinance.value) {
    fetchDashboard()
  }
})

watch(
  () => perspective.value,
  () => {
    if (!isPsychologistFinance.value) return
    fetchDashboard()
  },
)

const formatCurrency = (value: number) => {
  return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(value ?? 0)
}

const formatDateTime = (value?: string) => {
  if (!value) return 'Data indisponivel'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Data indisponivel'
  return date.toLocaleString('pt-BR')
}

const flowLabel = (flowType: string) => {
  const normalized = String(flowType || '').toLowerCase()
  const labels: Record<string, string> = {
    patient_session_payment: 'Paciente -> Psicologo (sessao)',
    psychologist_subscription: 'Psicologo -> Plataforma (assinatura)',
    psychologist_token_overage: 'Psicologo -> Plataforma (excedente de tokens)',
    psychologist_ai_feature: 'Psicologo -> Plataforma (IA avancada)',
    psychologist_to_accountant: 'Psicologo -> Contador (via plataforma)',
  }
  return labels[normalized] || normalized || 'Fluxo financeiro'
}

const shortHash = (value?: string) => {
  const raw = String(value || '').trim()
  if (!raw) return 'N/D'
  if (raw.length <= 18) return raw
  return `${raw.slice(0, 8)}...${raw.slice(-8)}`
}
</script>

<template>
  <OwnerFinanceDashboard v-if="isOwnerFinance" />
  <AccountantDashboard v-else-if="isAccountantFinance" />
  <PatientFinanceDashboard v-else-if="isPatientFinance" />
  <div v-else class="app-page">
    <header class="animate-fade-in-up">
      <h2 class="app-title">Financeiro</h2>
      <p class="app-subtitle">Visão geral de faturamento e despesas mensais.</p>
    </header>

    <div v-if="isLoading && !dashboardData" class="flex justify-center py-20"><Spinner class="w-10 h-10 text-slate-900" /></div>

    <div v-else>
      <Tabs v-model="activeTab" class="w-full">
        <TabsList class="app-tabs-list mb-8">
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
	                      <p
	                        v-if="dashboardData?.forecast?.recurring_expenses_breakdown?.counts"
	                        class="text-[10px] text-slate-500 font-black uppercase tracking-widest mt-1"
	                      >
	                        Recorrentes aplicadas:
	                        {{
	                          (dashboardData.forecast.recurring_expenses_breakdown.counts.applied_fixed || 0) +
	                          (dashboardData.forecast.recurring_expenses_breakdown.counts.applied_pct || 0)
	                        }}
	                        • Agendadas:
	                        {{
	                          (dashboardData.forecast.recurring_expenses_breakdown.counts.scheduled_fixed || 0) +
	                          (dashboardData.forecast.recurring_expenses_breakdown.counts.scheduled_pct || 0)
	                        }}
	                      </p>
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
              <CardDescription class="text-slate-500">Histórico de receita e despesa nos últimos 6 meses (despesa inclui recorrentes estimadas).</CardDescription>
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

          <Card class="rounded-[2.5rem] border-none shadow-none neu-card bg-paper overflow-hidden animate-fade-in-up delay-125">
            <CardHeader class="border-b border-slate-200/20 pb-5">
              <CardTitle class="text-xl font-bold text-slate-800">Transacoes Mock de Pagamento</CardTitle>
              <CardDescription class="text-slate-500">
                {{ mockPaymentNotice }}
              </CardDescription>
            </CardHeader>
            <CardContent class="pt-6 space-y-3">
              <div
                v-for="tx in mockTransactions.slice(0, 10)"
                :key="tx.id"
                class="p-4 rounded-2xl bg-paper neu-card-sm border-none hover:bg-white/70 transition-all"
              >
                <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <p class="text-sm font-bold text-slate-900">{{ flowLabel(tx.flow_type) }}</p>
                    <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 mt-1">
                      {{ tx.id }} • {{ formatDateTime(tx.created_at) }}
                    </p>
                    <p class="text-xs text-slate-500 mt-1">
                      {{ tx.payer?.display_name || 'Pagador' }} -> {{ tx.payee?.display_name || 'Recebedor' }}
                    </p>
                    <p class="text-[11px] text-slate-500 mt-1">
                      Integridade: <strong>{{ tx.integrity?.ok ? 'OK' : 'Falha' }}</strong> •
                      Hash: {{ shortHash(tx.security?.chain_hash) }}
                    </p>
                  </div>
                  <div class="text-left sm:text-right">
                    <p class="text-[10px] font-black uppercase tracking-widest text-slate-400">Status</p>
                    <p class="text-sm font-bold text-slate-800">{{ tx.status }}</p>
                    <p class="text-sm font-black text-slate-900 mt-1">
                      Bruto {{ formatCurrency(tx.amount || 0) }}
                    </p>
                    <p class="text-xs text-slate-500">
                      Fee {{ formatCurrency(tx.platform_fee_amount || 0) }} • Liquido {{ formatCurrency(tx.net_amount || 0) }}
                    </p>
                  </div>
                </div>
              </div>
              <div v-if="mockTransactions.length === 0" class="text-center py-8 text-sm text-slate-500 italic">
                Nenhuma transacao mock registrada ainda.
              </div>
            </CardContent>
          </Card>

	          <!-- Recurring Expenses -->
		          <Card class="rounded-[2.5rem] border-none shadow-none neu-card bg-paper overflow-hidden animate-fade-in-up delay-150">
		            <CardHeader class="border-b border-slate-200/20 pb-5">
		              <CardTitle class="text-xl font-bold text-slate-800">Despesas Recorrentes</CardTitle>
		              <CardDescription class="text-slate-500">Configure custos operacionais fixos ou variáveis.</CardDescription>
		            </CardHeader>
		            <CardContent class="pt-6 space-y-4">
		              <div class="flex items-center justify-between gap-3">
		                <p class="text-[11px] leading-relaxed text-slate-500 max-w-2xl">
		                  Ajuste valores e recorrências. Ao mudar um valor, informe a partir de qual data ele entra em vigor.
		                </p>
		                <Button class="rounded-full bg-slate-800 text-white h-9 px-3.5 text-xs font-semibold hover:bg-slate-700 hover:shadow-lg hover:-translate-y-px hover:scale-105 active:scale-95 transition-all shadow-md flex items-center gap-1.5" @click="addBlankExpenseRow">
		                  <Plus class="w-3.5 h-3.5" />
		                  Nova Despesa
		                </Button>
		              </div>

		              <Table class="text-[12px] leading-4" wrapperClass="rounded-xl border border-slate-200/80 bg-white/30 shadow-[inset_0_1px_0_rgba(255,255,255,0.75)]">
		                <TableHeader class="bg-slate-50/80 sticky top-0 z-10 backdrop-blur supports-[backdrop-filter]:bg-slate-50/70">
		                  <TableRow class="hover:bg-transparent">
		                    <TableHead class="px-2.5">Despesa</TableHead>
		                    <TableHead class="px-2.5">Recorrência</TableHead>
		                    <TableHead class="px-2.5">Venc.</TableHead>
		                    <TableHead class="px-2.5">Tipo</TableHead>
		                    <TableHead class="px-2.5">Valor</TableHead>
		                    <TableHead class="px-2.5">Base (%)</TableHead>
		                    <TableHead class="px-2.5">Válido a partir</TableHead>
		                    <TableHead class="px-2.5 text-right">Ações</TableHead>
		                  </TableRow>
		                </TableHeader>
		                <TableBody>
		                  <template v-if="isLoadingExpenses">
		                    <TableRow v-for="i in 5" :key="'skeleton-'+i" class="odd:bg-white/70 even:bg-slate-50/20">
		                      <TableCell class="py-2 px-2.5 min-w-[200px]"><div class="h-8 bg-slate-200 rounded-lg animate-pulse" /></TableCell>
		                      <TableCell class="py-2 px-2.5 min-w-[132px]"><div class="h-8 bg-slate-200 rounded-lg animate-pulse" /></TableCell>
		                      <TableCell class="py-2 px-2.5 min-w-[76px]"><div class="h-8 bg-slate-200 rounded-lg animate-pulse" /></TableCell>
		                      <TableCell class="py-2 px-2.5 min-w-[120px]"><div class="h-8 bg-slate-200 rounded-lg animate-pulse" /></TableCell>
		                      <TableCell class="py-2 px-2.5 min-w-[120px]"><div class="h-8 bg-slate-200 rounded-lg animate-pulse" /></TableCell>
		                      <TableCell class="py-2 px-2.5 min-w-[148px]"><div class="h-8 bg-slate-200 rounded-lg animate-pulse" /></TableCell>
		                      <TableCell class="py-2 px-2.5 min-w-[132px]"><div class="h-8 bg-slate-200 rounded-lg animate-pulse" /></TableCell>
		                      <TableCell class="py-2 px-2.5 text-right min-w-[124px]"><div class="h-7 w-20 bg-slate-200 rounded-full animate-pulse ml-auto" /></TableCell>
		                    </TableRow>
		                  </template>
		                  <TableRow v-for="row in recurringExpenseRows" :key="row.key" class="odd:bg-white/70 even:bg-slate-50/20">
		                    <TableCell class="py-2 px-2.5 min-w-[200px]">
		                      <Input
		                        v-model="row.draft.description"
		                        placeholder="Ex: Aluguel da sala"
		                        class="neu-input border-none h-8 rounded-lg px-2.5 text-[12px] font-medium placeholder:text-slate-400"
		                        :class="fieldErrors[row.key] ? '!border !border-red-400' : ''"
		                        @input="clearFieldError(row.key)"
		                      />
		                    </TableCell>
		                    <TableCell class="py-2 px-2.5 min-w-[132px]">
		                      <Select v-model="row.draft.recurrence">
		                        <SelectTrigger
		                          size="sm"
		                          class="bg-paper neu-input border-none rounded-lg h-8 px-2.5 text-[12px]"
		                        >
		                          <SelectValue />
		                        </SelectTrigger>
	                        <SelectContent>
	                          <SelectItem value="mensal">Mensal</SelectItem>
	                          <SelectItem value="bimestral">Bimestral</SelectItem>
	                          <SelectItem value="trimestral">Trimestral</SelectItem>
	                          <SelectItem value="semestral">Semestral</SelectItem>
	                          <SelectItem value="anual">Anual</SelectItem>
		                        </SelectContent>
		                      </Select>
		                    </TableCell>
		                    <TableCell class="py-2 px-2.5 min-w-[76px]">
		                      <Input
		                        type="number"
		                        v-model.number="row.draft.due_day"
		                        class="neu-input border-none h-8 rounded-lg px-2.5 text-[12px]"
		                        placeholder="Dia"
		                        min="1"
		                        max="31"
		                      />
		                    </TableCell>
		                    <TableCell class="py-2 px-2.5 min-w-[120px]">
		                      <Select v-model="row.draft.type" @update:modelValue="() => onExpenseTypeChange(row)">
		                        <SelectTrigger size="sm" class="bg-paper neu-input border-none rounded-lg h-8 px-2.5 text-[12px]">
		                          <SelectValue />
		                        </SelectTrigger>
	                        <SelectContent>
	                          <SelectItem value="fixo">Fixo</SelectItem>
	                          <SelectItem value="percentual">Percentual</SelectItem>
		                        </SelectContent>
		                      </Select>
		                    </TableCell>
		                    <TableCell class="py-2 px-2.5 min-w-[120px]">
		                      <Input
		                        v-if="row.draft.type === 'fixo'"
		                        type="number"
		                        v-model.number="row.draft.amount"
		                        class="neu-input border-none h-8 rounded-lg px-2.5 text-[12px] font-medium placeholder:text-slate-400"
		                        placeholder="R$ 0"
		                        @input="ensureValidFromIfNeeded(row)"
		                      />
		                      <Input
		                        v-else
		                        type="number"
		                        v-model.number="row.draft.percentage"
		                        class="neu-input border-none h-8 rounded-lg px-2.5 text-[12px] font-medium placeholder:text-slate-400"
		                        placeholder="% 0"
		                        @input="ensureValidFromIfNeeded(row)"
		                      />
		                    </TableCell>
		                    <TableCell class="py-2 px-2.5 min-w-[148px]">
		                      <Select v-model="row.draft.percentage_base">
		                        <SelectTrigger
		                          size="sm"
		                          class="bg-paper neu-input border-none rounded-lg h-8 px-2.5 text-[12px]"
		                          :disabled="row.draft.type !== 'percentual'"
		                        >
		                          <SelectValue />
	                        </SelectTrigger>
	                        <SelectContent>
	                          <SelectItem value="faturamento">Faturamento</SelectItem>
	                          <SelectItem value="lucro_bruto">Lucro bruto</SelectItem>
	                          <SelectItem value="lucro_liquido">Lucro líquido</SelectItem>
		                        </SelectContent>
		                      </Select>
		                    </TableCell>
                    <TableCell class="py-2 px-2.5 min-w-[132px]">
                      <div class="space-y-1">
                        <Input
                          type="date"
                          v-model="row.valueValidFrom"
                          class="neu-input border-none h-8 rounded-lg px-2.5 text-[12px]"
                        />
                        <p
                          v-if="isFutureValidFrom(row.valueValidFrom)"
                          class="text-[10px] leading-none text-amber-600 font-medium"
                        >
                          Entra em vigor em {{ formatShortPtDate(row.valueValidFrom) }}
                        </p>
                      </div>
                    </TableCell>
		                    <TableCell class="py-2 px-2.5 text-right min-w-[124px]">
		                      <div class="flex items-center justify-end gap-1">
		                        <Button
		                          class="rounded-full bg-slate-800 text-white h-7 w-7 p-0 shadow-sm hover:bg-slate-700 hover:shadow-md active:scale-95 transition-all"
		                          :disabled="row.isSaving || !hasAnyChange(row) || !row.draft.description?.trim() || ((hasValueChange(row) || row.valueValidFrom !== row.originalValueValidFrom) && !row.valueValidFrom)"
		                          @click="saveExpenseRow(row)"
		                          title="Salvar"
		                        >
		                          <Spinner v-if="row.isSaving" class="w-3 h-3" />
		                          <Check v-else class="w-3.5 h-3.5" />
		                        </Button>
		                        <Button
		                          variant="ghost"
		                          size="icon"
		                          class="rounded-full text-slate-400 hover:text-slate-900 h-7 w-7"
		                          :disabled="row.isSaving"
		                          @click="cancelExpenseRowEdits(row)"
		                          title="Cancelar"
		                        >
		                          <X class="w-3.5 h-3.5" />
		                        </Button>
		                        <Button
		                          variant="ghost"
		                          size="icon"
		                          class="rounded-full text-slate-300 hover:text-red-500 h-7 w-7"
		                          :disabled="row.isSaving || deletingId === row.serverId"
		                          @click="deleteExpenseRow(row)"
		                          title="Excluir"
		                        >
		                          <Spinner v-if="deletingId === row.serverId" class="w-3.5 h-3.5 text-slate-400" />
		                          <Trash2 v-else class="w-3.5 h-3.5" />
		                        </Button>
		                      </div>
		                    </TableCell>
	                  </TableRow>
	                </TableBody>
	              </Table>

	              <div v-if="!isLoadingExpenses && recurringExpenseRows.length === 0" class="text-center py-10">
	                <p class="text-slate-500 font-medium text-sm">Nenhuma despesa recorrente cadastrada</p>
		                <p class="text-slate-400 text-xs mt-1">Adicione despesas como aluguel, ferramentas e impostos para calcular o lucro liquido automaticamente.</p>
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
                <Button @click="addRecord" :disabled="isSubmittingRecord" class="rounded-full bg-slate-800 text-white h-12 hover:bg-slate-700 hover:shadow-lg hover:-translate-y-px hover:scale-105 active:scale-95 transition-all duration-300 shadow-md">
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
	                      <Button :disabled="markingPaidId === app.id" class="rounded-full bg-slate-800 text-white hover:bg-slate-700 hover:shadow-md hover:scale-105 active:scale-95 transition-all text-xs h-9 px-4 min-w-[110px] sm:min-w-[120px] shadow-sm" @click="markAsPaid(app.id)">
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
