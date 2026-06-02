<script setup lang="ts">
import { ref, onMounted, watch, computed } from 'vue'
import { useRoute, useRouter, onBeforeRouteLeave } from 'vue-router'
import { api } from '../services/api'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'
import { HoverCard, HoverCardContent, HoverCardTrigger } from '@/components/ui/hover-card'
import { Spinner } from '@/components/ui/spinner'
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/ui/accordion'
import { Checkbox } from '@/components/ui/checkbox'
import { CheckCircle2, Sparkles, Undo2, ChevronLeft, ChevronRight, Calendar as CalendarIcon, Check, X, ShieldAlert, Zap, Lock, Unlock, Users, Calendar, Trash2, FileText, Banknote } from 'lucide-vue-next'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { toast } from '@/components/ui/sonner'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { resolveAvatarUrl, avatarInitials, imageFileToAvatarDataUrl } from '@/lib/avatar'
import VoiceDictationInput from '@/components/ui/VoiceDictationInput.vue'
import PatientChat from '@/components/patient/PatientChat.vue'

const route = useRoute()
const router = useRouter()
const patientId = route.params.id as string

const patient = ref<any>(null)
const isLoading = ref(true)
const isUpdating = ref(false)
const isSavingNote = ref(false)
const activeTab = ref('info')

const evolutionNotes = ref<any[]>([])
const financialRecords = ref<any[]>([])
const contractTemplate = ref<any[]>([])
const newNote = ref('')
const isLoadingFinance = ref(false)
const isAccepting = ref(false)
const isProcessingAI = ref(false)
const isRefreshingAvatar = ref(false)
const isUploadingAvatar = ref(false)
const avatarInput = ref<HTMLInputElement | null>(null)
const dictationInputRef = ref<InstanceType<typeof VoiceDictationInput> | null>(null)
const trackers = ref<any[]>([])
const isLoadingTrackers = ref(false)
const isSavingTracker = ref(false)

const selectedDayOfWeek = ref('')
const selectedTime = ref('')

watch(patient, (newPatientVal) => {
  if (newPatientVal?.default_appointment) {
    selectedDayOfWeek.value = String(newPatientVal.default_appointment.day_of_week || '')
    selectedTime.value = String(newPatientVal.default_appointment.time || '')
  }
}, { immediate: true })

// ── Premium Weekly Availability Picker ────────────────────────────────────────
const showAvailabilityPicker = ref(false)
const availabilitySettings = ref<any>({})
const workingHoursSettings = ref<{start: string, end: string}>({ start: '07:00', end: '20:00' })

const fetchPsychologistAvailability = async () => {
  try {
    const res = await api.get('/psychologists/settings')
    availabilitySettings.value = res?.availability || {}
    if (res?.working_hours) {
      workingHoursSettings.value = res.working_hours
    }
  } catch (e) {
    console.error('Failed to fetch psychologist availability', e)
  }
}

const workingDays = [
  { value: 0, label: 'Seg' },
  { value: 1, label: 'Ter' },
  { value: 2, label: 'Qua' },
  { value: 3, label: 'Qui' },
  { value: 4, label: 'Sex' },
  { value: 5, label: 'Sáb' },
  { value: 6, label: 'Dom' }
]

const workingHoursList = computed(() => {
  const start = parseInt(workingHoursSettings.value.start.split(':')[0] || '7')
  const end = parseInt(workingHoursSettings.value.end.split(':')[0] || '20')
  const hours = []
  for (let h = start; h <= end; h++) {
    hours.push(`${h.toString().padStart(2, '0')}:00`)
  }
  return hours
})

const getWeeklySlotStatus = (dayIdx: number, hourStr: string) => {
  const dKey = dayIdx.toString()
  const hKey = parseInt(hourStr.split(':')[0]).toString()
  const state = availabilitySettings.value[dKey]?.[hKey]
  if (state === 'free') return { status: 'free', label: 'Livre' }
  if (state === 'flexible') return { status: 'flexible', label: 'Flexível' }
  if (state === 'blocked') return { status: 'blocked', label: 'Bloqueado' }
  return { status: 'inactive', label: 'Sem turno' }
}

const getSlotClasses = (dayIdx: number, hourStr: string) => {
  const slot = getWeeklySlotStatus(dayIdx, hourStr)
  const isSelected = selectedDayOfWeek.value === dayIdx.toString() && selectedTime.value === hourStr
  if (isSelected) {
    return 'h-8 w-full rounded-lg transition-all duration-300 flex items-center justify-center relative overflow-hidden bg-slate-900 text-white shadow-xl scale-[1.05] z-30 ring-2 ring-slate-900 ring-offset-1 cursor-pointer'
  }
  let baseColor = 'bg-white/5 border-slate-200/30 border border-dashed text-slate-400'
  if (slot.status === 'free') baseColor = 'bg-gradient-to-br from-emerald-400 to-emerald-600 text-white shadow-sm'
  if (slot.status === 'flexible') baseColor = 'bg-gradient-to-br from-amber-400 to-amber-600 text-white shadow-sm'
  if (slot.status === 'blocked') baseColor = 'bg-gradient-to-br from-slate-400 to-slate-600 text-white shadow-sm'
  const interactiveClasses = (slot.status === 'free' || slot.status === 'flexible')
    ? 'cursor-pointer hover:scale-[1.1] hover:z-10'
    : 'cursor-not-allowed opacity-80'
  return `h-8 w-full rounded-lg transition-all duration-300 flex items-center justify-center relative overflow-hidden ${baseColor} ${interactiveClasses}`
}

const selectedSlotLabel = computed(() => {
  if (!selectedDayOfWeek.value || !selectedTime.value) return null
  const dayNames = ['Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira', 'Sábado', 'Domingo']
  return `${dayNames[Number(selectedDayOfWeek.value)]}, ${selectedTime.value}`
})

function selectWeeklySlot(dayIdx: number, hourStr: string) {
  const status = getWeeklySlotStatus(dayIdx, hourStr).status
  if (status === 'free' || status === 'flexible') {
    selectedDayOfWeek.value = dayIdx.toString()
    selectedTime.value = hourStr
    showAvailabilityPicker.value = false
  }
}

watch(showAvailabilityPicker, async (isOpen) => {
  if (isOpen && Object.keys(availabilitySettings.value).length === 0) {
    await fetchPsychologistAvailability()
  }
})
const isGeneratingTrackers = ref(false)
const newTracker = ref({
  title: '',
  description: '',
  target_value: undefined as number | undefined,
  current_value: 0,
  unit: '',
  frequency: 'semanal'
})
const targetValueInput = computed({
  get: () => newTracker.value.target_value ?? undefined,
  set: (value: string | number | undefined) => {
    if (value === '' || value === undefined) {
      newTracker.value.target_value = undefined
      return
    }

    const parsed = typeof value === 'number' ? value : Number(value)
    newTracker.value.target_value = Number.isFinite(parsed) ? parsed : undefined
  },
})
const preConsultationReport = ref<any | null>(null)
const isLoadingPreConsultation = ref(false)
const isImproveWithAIDisabled = computed(() => isProcessingAI.value || !newNote.value.trim())
const isImproveAIBlockedByEmptyContent = computed(() => !isProcessingAI.value && !newNote.value.trim())
const isImproveAIProcessing = computed(() => isProcessingAI.value)

const tabs = [
  { id: 'info', label: 'Dados Gerais', icon: '👤' },
  { id: 'evolution', label: 'Evolução', icon: '📝' },
  { id: 'followups', label: 'Acompanhamentos', icon: '🎯' },
  { id: 'chat', label: 'Chat', icon: '💬' },
  { id: 'finance', label: 'Financeiro', icon: '💰' },
  { id: 'docs', label: 'Contrato', icon: '📄' }
]
const tabIds = tabs.map(tab => tab.id)
const isPreConsultationContext = computed(() => String(route.query.context || '') === 'pre-consulta')
const preConsultationAppointmentId = computed(() => String(route.query.appointment_id || '').trim())
const preReportStatus = computed(() => String(preConsultationReport.value?.status || ''))
const preReportMessage = computed(() => String(preConsultationReport.value?.message || ''))

const normalizePaymentTiming = (value: string | undefined | null) => {
  const normalized = String(value || '').toLowerCase().trim()
  if (normalized === 'antes_consulta' || normalized === 'antes_da_consulta') return 'antes_da_consulta'
  if (normalized === 'apos_consulta' || normalized === 'apos_da_consulta') return 'apos_da_consulta'
  return 'apos_da_consulta'
}

const syncActiveTabFromRoute = () => {
  const queryTab = String(route.query.tab || '')
  if (tabIds.includes(queryTab)) {
    activeTab.value = queryTab
  }
  if (isPreConsultationContext.value) {
    activeTab.value = 'evolution'
  }
}

const fetchPatientData = async () => {
  try {
    isLoading.value = true
    const data = await api.get(`/patients/${patientId}`)
    // Ensure defaults for new fields if they don't exist in DB
    patient.value = {
      payment_modality: 'por_sessao',
      payment_timing: 'apos_da_consulta',
      value_per_session: 0,
      value_per_month: null,
      ...data
    }
    patient.value.payment_timing = normalizePaymentTiming(patient.value.payment_timing)
    await Promise.all([
      fetchEvolutionNotes(), 
      fetchFinancialRecords(),
      fetchContractTemplate(),
      fetchTrackers()
    ])
    if (isPreConsultationContext.value && preConsultationAppointmentId.value) {
      await fetchPreConsultationReport()
    }
  } catch (error: any) {
    console.error('Failed to fetch patient:', error)
    if (error.message?.includes('401')) {
      toast.error('Sessão expirada. Por favor, faça login novamente.')
      router.push('/login')
    }
  } finally {
    isLoading.value = false
  }
}

const fetchEvolutionNotes = async () => {
  try {
    evolutionNotes.value = await api.get(`/patients/${patientId}/evolution-notes`)
  } catch (error) {
    console.error('Failed to fetch notes:', error)
  }
}

const fetchFinancialRecords = async () => {
  try {
    isLoadingFinance.value = true
    financialRecords.value = await api.get(`/finance/records?patient_id=${patientId}`)
  } catch (error) {
    console.error('Failed to fetch finance records:', error)
  } finally {
    isLoadingFinance.value = false
  }
}

const fetchTrackers = async () => {
  try {
    isLoadingTrackers.value = true
    trackers.value = await api.get(`/patients/${patientId}/trackers`)
  } catch (error) {
    console.error('Failed to fetch trackers:', error)
  } finally {
    isLoadingTrackers.value = false
  }
}

const fetchContractTemplate = async () => {
  try {
    const settingsResponse = await api.get('/psychologists/settings')
    contractTemplate.value = settingsResponse.base_contract || []
  } catch (error) {
    console.error('Failed to fetch contract template:', error)
  }
}

const fetchPreConsultationReport = async (force = false) => {
  if (!preConsultationAppointmentId.value) return
  try {
    isLoadingPreConsultation.value = true
    const suffix = force ? '?force=1' : ''
    preConsultationReport.value = await api.get(`/clinic/ai/pre-report/${preConsultationAppointmentId.value}${suffix}`)
  } catch (error: any) {
    console.error('Failed to fetch pre-consultation report:', error)
    toast.error(error?.response?.data?.detail || 'Não foi possível carregar o relatório pré-consulta.')
  } finally {
    isLoadingPreConsultation.value = false
  }
}

const isSectionAccepted = (index: number) => {
  return patient.value?.contract_acceptance?.some((a: any) => a.section_index === index && a.accepted)
}

const toggleAcceptance = async (index: number) => {
  try {
    isAccepting.value = true
    const currentAcceptance = [...(patient.value.contract_acceptance || [])]
    const existingIdx = currentAcceptance.findIndex((a: any) => a.section_index === index)
    
    if (existingIdx > -1) {
      currentAcceptance[existingIdx].accepted = !currentAcceptance[existingIdx].accepted
      currentAcceptance[existingIdx].timestamp = new Date().toISOString()
    } else {
      currentAcceptance.push({
        section_index: index,
        accepted: true,
        timestamp: new Date().toISOString()
      })
    }
    
    // Send only changed fields to avoid overwriting concurrent modifications
    await api.put(`/patients/${patientId}`, {
      contract_acceptance: currentAcceptance
    })

    patient.value.contract_acceptance = currentAcceptance

    // Auto-update global status
    const acceptedCount = currentAcceptance.filter(a => a.accepted).length
    const totalSections = contractTemplate.value.length

    if (totalSections > 0 && acceptedCount === totalSections) {
      patient.value.contract_status = 'Assinado'
      await api.put(`/patients/${patientId}`, { contract_status: 'Assinado' })
    } else {
      patient.value.contract_status = 'Pendente'
      await api.put(`/patients/${patientId}`, { contract_status: 'Pendente' })
    }
  } catch (error) {
    console.error('Failed to toggle acceptance:', error)
  } finally {
    isAccepting.value = false
  }
}

const lastDraft = ref('')
const aiDraftMeta = ref<{
  draftId: string
  promptVersion?: string
  model?: string
  generatedContent: string
} | null>(null)

const flushPendingDictation = async () => {
  if (dictationInputRef.value?.isSessionActive()) {
    await dictationInputRef.value.sendDictation()
  }
}

const saveNote = async () => {
  await flushPendingDictation()
  if (!newNote.value.trim()) return
  if (!confirm('Confirmar o registro desta evolução?')) return
  try {
    isSavingNote.value = true
    const payload: any = { content: newNote.value.trim() }
    if (aiDraftMeta.value?.draftId) {
      payload.source = 'ai_assisted'
      payload.ai_draft_id = aiDraftMeta.value.draftId
      payload.ai_prompt_version = aiDraftMeta.value.promptVersion || null
      payload.ai_model_id = aiDraftMeta.value.model || null
    }
    await api.post(`/patients/${patientId}/evolution-notes`, payload)
    newNote.value = ''
    lastDraft.value = ''
    aiDraftMeta.value = null
    await fetchEvolutionNotes()
  } catch (error) {
    console.error('Failed to save note:', error)
  } finally {
    isSavingNote.value = false
  }
}

const createTracker = async () => {
  if (!newTracker.value.title.trim()) return
  try {
    isSavingTracker.value = true
    await api.post(`/patients/${patientId}/trackers`, {
      title: newTracker.value.title.trim(),
      description: newTracker.value.description || null,
      target_value: newTracker.value.target_value ?? null,
      current_value: Number(newTracker.value.current_value || 0),
      unit: newTracker.value.unit || null,
      frequency: newTracker.value.frequency || 'semanal',
      source: 'manual'
    })
    newTracker.value = {
      title: '',
      description: '',
      target_value: undefined,
      current_value: 0,
      unit: '',
      frequency: 'semanal'
    }
    await fetchTrackers()
    toast.success('Acompanhamento criado.')
  } catch (error) {
    console.error('Failed to create tracker:', error)
    toast.error('Erro ao criar acompanhamento.')
  } finally {
    isSavingTracker.value = false
  }
}

const patchTracker = async (trackerId: string, payload: Record<string, any>) => {
  try {
    await api.patch(`/patients/${patientId}/trackers/${trackerId}`, payload)
    await fetchTrackers()
  } catch (error) {
    console.error('Failed to update tracker:', error)
    toast.error('Erro ao atualizar acompanhamento.')
  }
}

const deleteTracker = async (trackerId: string) => {
  if (!confirm('Remover este acompanhamento?')) return
  try {
    await api.delete(`/patients/${patientId}/trackers/${trackerId}`)
    await fetchTrackers()
    toast.success('Acompanhamento removido.')
  } catch (error) {
    console.error('Failed to delete tracker:', error)
    toast.error('Erro ao remover acompanhamento.')
  }
}

const generateTrackersWithAI = async () => {
  try {
    isGeneratingTrackers.value = true
    const sourceText = newNote.value.trim() || evolutionNotes.value?.[0]?.content || ''
    const response: any = await api.post(`/patients/${patientId}/ai/generate-trackers`, { text: sourceText })
    await fetchTrackers()
    toast.success(`${response.created_count || 0} acompanhamento(s) criado(s) pela IA.`)
  } catch (error) {
    console.error('Failed to generate trackers with AI:', error)
    toast.error('Falha ao gerar acompanhamentos com IA.')
  } finally {
    isGeneratingTrackers.value = false
  }
}

const processWithAI = async () => {
  if (!newNote.value.trim()) return
  try {
    isProcessingAI.value = true
    const originalDraft = newNote.value.trim()
    const response = await api.post(`/patients/${patientId}/ai/process-evolution`, { draft: originalDraft })
    if (response.processed_content) {
      lastDraft.value = originalDraft
      newNote.value = response.processed_content
      aiDraftMeta.value = {
        draftId: response.draft_id,
        promptVersion: response.prompt_version,
        model: response.model,
        generatedContent: response.processed_content,
      }
      toast.info('Texto expandido pela IA. Use "Desfazer" se preferir o original.')
    }
  } catch (error) {
    console.error('Failed to process with AI:', error)
    const detail = (error as any)?.response?.data?.detail
    toast.error(detail || 'Erro ao processar com IA. Tente novamente.')
  } finally {
    isProcessingAI.value = false
  }
}

const revertAI = () => {
  if (lastDraft.value) {
    newNote.value = lastDraft.value
    lastDraft.value = ''
    aiDraftMeta.value = null
    toast.info('Texto original restaurado.')
  }
}

const openEvolutionPromptManager = () => {
  router.push({
    path: '/curator',
    query: {
      tab: 'prompts',
      prompt_id: 'evolution.instructions',
    },
  })
}

const updatePatient = async () => {
  try {
    isUpdating.value = true

    const defaultAppointment = (selectedDayOfWeek.value && selectedTime.value)
      ? { day_of_week: Number(selectedDayOfWeek.value), time: selectedTime.value }
      : null

    // Send only fields that exist in the PatientUpdate schema — avoids PGRST204 errors
    // from virtual/computed fields that are not columns in the `patients` table.
    const payload: Record<string, any> = {
      name: patient.value.name,
      email: patient.value.email,
      phone: patient.value.phone,
      birth_date: patient.value.birth_date,
      cpf: patient.value.cpf,
      address: patient.value.address,
      occupation: patient.value.occupation,
      emergency_contact_name: patient.value.emergency_contact_name,
      emergency_contact_phone: patient.value.emergency_contact_phone,
      notes: patient.value.notes,
      lgpd_consent: patient.value.lgpd_consent,
      lgpd_consent_at: patient.value.lgpd_consent_at,
      lgpd_consent_version: patient.value.lgpd_consent_version,
      avatar_custom_url: patient.value.avatar_custom_url,
      modality: patient.value.modality,
      contract_status: patient.value.contract_status,
      value_per_session: patient.value.value_per_session,
      value_per_month: patient.value.value_per_month,
      recurrence: patient.value.recurrence,
      discharge_date: patient.value.discharge_date,
      payment_modality: patient.value.payment_modality,
      payment_timing: patient.value.payment_timing,
      session_discount_value: patient.value.session_discount_value,
      active: patient.value.active,
      default_appointment: defaultAppointment,
    }

    await api.put(`/patients/${patientId}`, payload)
    // Reflect the saved default_appointment back into the local state
    patient.value.default_appointment = defaultAppointment
    toast.success('Paciente atualizado com sucesso!')
    
    if (patient.value.active && !defaultAppointment) {
      alert(
        "Lembrete importante:\n\n" +
        "Este paciente está ATIVO, mas ainda não possui um horário fixo de agendamento configurado.\n\n" +
        "As próximas consultas dele não serão geradas na agenda automaticamente até que você selecione um horário padrão na seção correspondente."
      )
    }
  } catch (error: any) {
    console.error('Failed to update patient:', error)
    toast.error(error.message || 'Erro ao salvar alterações.')
  } finally {
    isUpdating.value = false
  }
}

const archivePatient = async () => {
  const options = [
    "Desistência do paciente (não quer mais continuar)",
    "Inadimplência / Motivos financeiros",
    "Alta clínica / Tratamento concluído",
    "Óbito do paciente",
    "Outro motivo"
  ]
  
  const msg = "Para arquivar o paciente, selecione o motivo informando o número correspondente:\n\n" + 
              options.map((opt, i) => `${i + 1}. ${opt}`).join("\n")
              
  const choice = window.prompt(msg, "1")
  if (choice === null) return // Canceled
  
  const choiceIdx = parseInt(choice.trim()) - 1
  let reason = ""
  
  if (choiceIdx >= 0 && choiceIdx < options.length) {
    reason = options[choiceIdx]
    if (choiceIdx === 4) { // Outro
      const customReason = window.prompt("Por favor, digite o motivo do arquivamento:")
      if (!customReason) return // Canceled
      reason = customReason
    }
  } else {
    toast.error("Opção inválida. Arquivamento cancelado.")
    return
  }
  
  try {
    isUpdating.value = true
    await api.delete(`/patients/${patientId}?reason=${encodeURIComponent(reason)}`)
    toast.success('Paciente arquivado com sucesso!')
    router.push('/patients')
  } catch (error: any) {
    console.error('Failed to archive patient:', error)
    toast.error(error.message || 'Erro ao arquivar paciente.')
  } finally {
    isUpdating.value = false
  }
}

const reactivatePatient = async () => {
  try {
    isUpdating.value = true
    await api.post(`/patients/${patientId}/reactivate`)
    if (patient.value) {
      patient.value.active = true
      patient.value.default_appointment = null
    }
    toast.success('Paciente reativado com sucesso!')
  } catch (error: any) {
    console.error('Failed to reactivate patient:', error)
    toast.error(error.message || 'Erro ao reativar paciente.')
  } finally {
    isUpdating.value = false
  }
}

const isSlotEmpty = computed(() => {
  return patient.value?.active && !selectedDayOfWeek.value && !selectedTime.value
})

const goBack = () => {
  if (isSlotEmpty.value) {
    const confirmExit = confirm(
      "Atenção: Este paciente está ativo, mas não possui um horário de agendamento fixo configurado na agenda ainda.\n\n" +
      "Deseja sair mesmo assim ou prefere definir um horário agora?"
    )
    if (!confirmExit) return
  }
  router.back()
}

onBeforeRouteLeave((to, from, next) => {
  if (isSlotEmpty.value) {
    const confirmExit = confirm(
      "Atenção: Este paciente está ativo, mas não possui um horário de agendamento fixo configurado na agenda ainda.\n\n" +
      "Deseja sair mesmo assim ou prefere definir um horário agora?"
    )
    if (!confirmExit) {
      next(false)
      return
    }
  }
  next()
})



// Lógica de Faturamento Dinâmico de Pacote Mensal
const WEEKDAYS_PT = ["", "Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"]
const selectedBillingMonth = ref(new Date())
const monthAppointments = ref<any[]>([])
const isLoadingBilling = ref(false)
const psychologistSettings = ref<any>(null)

const fetchPsychologistSettings = async () => {
  try {
    const res = await api.get('/psychologists/settings')
    psychologistSettings.value = res
  } catch (err) {
    console.error('Failed to load settings:', err)
  }
}

const fetchBillingData = async () => {
  if (!patient.value) return
  try {
    isLoadingBilling.value = true
    const year = selectedBillingMonth.value.getFullYear()
    const month = selectedBillingMonth.value.getMonth()
    const startStr = new Date(year, month, 1, 0, 0, 0).toISOString()
    const endStr = new Date(year, month + 1, 0, 23, 59, 59).toISOString()
    const res = await api.get('/appointments', { params: { start: startStr, end: endStr } })
    monthAppointments.value = (res || []).filter((app: any) => app.patient_id === patientId)
  } catch (error) {
    console.error('Failed to fetch billing data:', error)
  } finally {
    isLoadingBilling.value = false
  }
}

const prevBillingMonth = () => {
  const d = new Date(selectedBillingMonth.value)
  d.setMonth(d.getMonth() - 1)
  selectedBillingMonth.value = d
  fetchBillingData()
}

const nextBillingMonth = () => {
  const d = new Date(selectedBillingMonth.value)
  d.setMonth(d.getMonth() + 1)
  selectedBillingMonth.value = d
  fetchBillingData()
}

const getWeekdayOccurrences = (year: number, month: number, dayOfWeek: number) => {
  const jsDayOfWeek = dayOfWeek === 7 ? 0 : dayOfWeek
  let count = 0
  const date = new Date(year, month, 1)
  while (date.getMonth() === month) {
    if (date.getDay() === jsDayOfWeek) {
      count++
    }
    date.setDate(date.getDate() + 1)
  }
  return count
}

const occurrencesCount = computed(() => {
  const dow = patient.value?.default_appointment?.day_of_week
  if (!dow) return 0
  const year = selectedBillingMonth.value.getFullYear()
  const month = selectedBillingMonth.value.getMonth()
  return getWeekdayOccurrences(year, month, dow)
})

const sessionValueBase = computed(() => {
  const occurrences = occurrencesCount.value
  if (!occurrences) return 0
  const packageVal = patient.value?.value_per_month || 0
  return packageVal / occurrences
})

const cancelledAppointments = computed(() => {
  return monthAppointments.value.filter((app: any) => app.status === 'cancelado')
})

const activeAppointmentsInMonth = computed(() => {
  return monthAppointments.value.filter((app: any) => app.status !== 'cancelado')
})

const discountSessionsCount = computed(() => {
  return cancelledAppointments.value.filter((app: any) => {
    return app.cancelled_by === 'psychologist' || app.is_justified
  }).length
})

const totalDiscountValue = computed(() => {
  return discountSessionsCount.value * sessionValueBase.value
})

const finalBillingValue = computed(() => {
  const packageVal = patient.value?.value_per_month || 0
  return Math.max(0, packageVal - totalDiscountValue.value)
})

const toggleAbono = async (appointment: any) => {
  try {
    const updatedJustified = !appointment.is_justified
    await api.patch(`/appointments/${appointment.id}`, {
      is_justified: updatedJustified
    })
    appointment.is_justified = updatedJustified
    toast.success(updatedJustified ? 'Abono ativado com sucesso! Falta foi descontada do pacote.' : 'Abono removido. A sessão será cobrada.')
    await fetchBillingData()
  } catch (error) {
    console.error('Failed to toggle abono:', error)
    toast.error('Erro ao atualizar abono.')
  }
}

const cancelAppointmentWithDetails = async (appointment: any, cancelledBy: 'psychologist' | 'patient') => {
  try {
    const now = new Date()
    const appStart = new Date(appointment.start_time)
    let isJustified = false
    
    if (cancelledBy === 'psychologist') {
      isJustified = true
    } else {
      const windowHours = psychologistSettings.value?.cancellation_window_hours ?? 24
      const hoursDiff = (appStart.getTime() - now.getTime()) / (1000 * 60 * 60)
      if (hoursDiff >= windowHours) {
        isJustified = true
      }
    }
    
    await api.patch(`/appointments/${appointment.id}`, {
      status: 'cancelado',
      cancelled_by: cancelledBy,
      cancelled_at: now.toISOString(),
      is_justified: isJustified
    })
    
    toast.success(
      cancelledBy === 'psychologist' 
        ? 'Consulta cancelada pelo terapeuta (abonada).' 
        : `Consulta cancelada pelo paciente. ${isJustified ? 'Abonada automaticamente (dentro do prazo).' : 'Sem abono automático (fora do prazo).'}`
    )
    await fetchBillingData()
  } catch (error) {
    console.error('Failed to cancel appointment:', error)
    toast.error('Erro ao cancelar consulta.')
  }
}

const restoreAppointment = async (appointment: any) => {
  try {
    await api.patch(`/appointments/${appointment.id}`, {
      status: 'agendado',
      cancelled_by: null,
      cancelled_at: null,
      is_justified: false
    })
    toast.success('Consulta restaurada com sucesso.')
    await fetchBillingData()
  } catch (error) {
    console.error('Failed to restore appointment:', error)
    toast.error('Erro ao restaurar consulta.')
  }
}

const formatDate = (dateStr: string) => {
  return new Date(dateStr).toLocaleDateString('pt-BR', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit'
  })
}

const exportPreConsultationReport = () => {
  const markdown = preConsultationReport.value?.report_markdown
  if (!markdown) return
  const blob = new Blob([markdown], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `pre-consulta-${patient.value?.name || 'paciente'}.md`
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}

const patientAvatar = () => resolveAvatarUrl(patient.value)
const patientInitials = () => avatarInitials(patient.value?.name)

const openAvatarPicker = () => {
  avatarInput.value?.click()
}

const handleAvatarFileChange = async (event: Event) => {
  if (!patient.value) return
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) return

  try {
    isUploadingAvatar.value = true
    const dataUrl = await imageFileToAvatarDataUrl(file, { maxSize: 512, quality: 0.82 })
    await api.put(`/patients/${patientId}`, { avatar_custom_url: dataUrl })
    patient.value.avatar_custom_url = dataUrl
    patient.value.avatar_url = dataUrl
    patient.value.avatar_source = 'manual'
    toast.success('Foto do paciente atualizada.')
  } catch (error: any) {
    console.error('Failed to upload avatar:', error)
    toast.error(error?.message || 'Erro ao enviar imagem.')
  } finally {
    isUploadingAvatar.value = false
    if (target) target.value = ''
  }
}

const refreshAutoAvatar = async () => {
  if (!patient.value) return
  try {
    isRefreshingAvatar.value = true
    const refreshed = await api.post(`/patients/${patientId}/avatar/refresh`, {})
    patient.value = { ...patient.value, ...refreshed }
    toast.success('Avatar reprocessado.')
  } catch (error) {
    console.error('Failed to refresh avatar:', error)
    toast.error('Não foi possível atualizar o avatar automático.')
  } finally {
    isRefreshingAvatar.value = false
  }
}

const clearCustomAvatar = async () => {
  if (!patient.value) return
  try {
    isRefreshingAvatar.value = true
    await api.put(`/patients/${patientId}`, { avatar_custom_url: null })
    const refreshed = await api.post(`/patients/${patientId}/avatar/refresh`, {})
    patient.value = { ...patient.value, ...refreshed }
    toast.success('Foto manual removida.')
  } catch (error) {
    console.error('Failed to clear custom avatar:', error)
    toast.error('Não foi possível remover a foto manual.')
  } finally {
    isRefreshingAvatar.value = false
  }
}

onMounted(() => {
  syncActiveTabFromRoute()
  fetchPatientData()
  if (activeTab.value === 'finance') {
    fetchBillingData()
    fetchPsychologistSettings()
  }
})

watch(activeTab, (newTab) => {
  if (newTab === 'finance') {
    fetchBillingData()
    fetchPsychologistSettings()
  }
})

watch(() => route.query.tab, syncActiveTabFromRoute)
watch(
  () => [route.query.context, route.query.appointment_id],
  async () => {
    syncActiveTabFromRoute()
    if (isPreConsultationContext.value && preConsultationAppointmentId.value) {
      await fetchPreConsultationReport()
    }
  }
)
</script>

<template>
  <div v-if="isLoading" class="flex items-center justify-center h-full"><Spinner class="w-12 h-12 text-slate-900" /></div>
  <div v-else-if="patient" class="app-page">
    <header class="app-header sm:items-center">
      <div class="flex items-center gap-3 sm:gap-4 w-full sm:w-auto">
        <Button variant="outline" size="sm" @click="goBack" class="rounded-full bg-white/50 border-none shadow-sm h-10 px-6 hover:scale-105 active:scale-95 transition-all">← Voltar</Button>
        <Avatar class="w-14 h-14 rounded-2xl shadow-md">
          <AvatarImage :src="patientAvatar()" />
          <AvatarFallback class="bg-slate-900 text-white font-bold">
            {{ patientInitials() }}
          </AvatarFallback>
        </Avatar>
        <div>
          <h2 class="app-title">{{ patient.name }}</h2>
          <div class="flex items-center gap-2 mt-1">
            <span class="text-xs text-slate-500 font-medium">{{ patient.modality }}</span>
            <span class="w-1 h-1 rounded-full bg-slate-300"></span>
            <span class="text-xs text-slate-400 font-medium">{{ patient.recurrence }}</span>
          </div>
        </div>
      </div>
      <div v-if="patient.contract_status" :class="['px-6 py-2 rounded-full text-[10px] font-black uppercase tracking-widest shadow-lg transition-all hover:scale-105 self-start sm:self-auto', patient.contract_status === 'Assinado' ? 'bg-emerald-500 text-white' : 'bg-amber-100 text-amber-700 border border-amber-200/50']">
        {{ patient.contract_status }}
      </div>
    </header>

    <!-- Banner de Alerta de Paciente Arquivado -->
    <div 
      v-if="!patient.active" 
      class="mb-6 p-5 rounded-3xl bg-amber-50/70 border border-amber-200/50 flex flex-col sm:flex-row items-center justify-between gap-4 shadow-sm animate-fade-in-up"
    >
      <div class="flex items-center gap-3">
        <span class="text-xl">📁</span>
        <div>
          <p class="text-xs font-bold text-amber-800">Paciente Arquivado</p>
          <p class="text-[11px] text-amber-700/90 mt-0.5">
            Este prontuário está arquivado. Para realizar novos agendamentos, registrar evoluções ou transações financeiras, reative o paciente.
          </p>
          <p v-if="patient.archive_reason" class="text-[10px] text-amber-600/80 font-bold uppercase tracking-wider mt-1.5 flex items-center gap-1.5 flex-wrap">
            <span>Motivo: <strong>{{ patient.archive_reason }}</strong></span>
            <span v-if="patient.archived_at" class="opacity-60">•</span>
            <span v-if="patient.archived_at" class="opacity-80">Arquivado em: {{ new Date(patient.archived_at).toLocaleDateString('pt-BR') }} às {{ new Date(patient.archived_at).toLocaleTimeString('pt-BR', {hour: '2-digit', minute:'2-digit'}) }}</span>
          </p>
        </div>
      </div>
      <Button 
        @click="reactivatePatient" 
        size="sm"
        class="h-9 px-4 rounded-full bg-amber-600 hover:bg-amber-700 text-white border-none transition-all duration-300 flex items-center gap-1.5 self-end sm:self-auto text-[10px] font-black uppercase tracking-widest cursor-pointer"
      >
        <Undo2 class="w-3.5 h-3.5" />
        Reativar Paciente
      </Button>
    </div>

    <div class="app-tabs-bar animate-fade-in-up delay-75">
      <button v-for="tab in tabs" :key="tab.id" @click="activeTab = tab.id" :class="['px-6 py-2.5 rounded-xl text-sm font-bold transition-all whitespace-nowrap', activeTab === tab.id ? 'bg-slate-900 text-white shadow-xl scale-105' : 'text-slate-500 hover:text-slate-800 hover:bg-white/40']">
        <span class="mr-2">{{ tab.icon }}</span>{{ tab.label }}
      </button>
    </div>

    <div class="mt-2 animate-fade-in-up delay-150">
      <Card v-if="activeTab === 'info'" class="app-card-soft">
        <CardHeader class="border-b border-slate-200/20 pb-6 flex items-center gap-4">
          <div class="w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20 flex-shrink-0">
            <Users class="w-6 h-6" />
          </div>
          <CardTitle class="text-2xl font-bold text-slate-800">Dados Gerais</CardTitle>
        </CardHeader>
        <CardContent class="grid gap-10 pt-8">
          <div class="p-6 rounded-[2rem] bg-slate-50/60 border border-slate-200/40">
            <div class="flex flex-col md:flex-row md:items-center gap-6">
              <div class="flex items-center gap-4">
                <Avatar class="w-20 h-20 rounded-[1.5rem] shadow-md">
                  <AvatarImage :src="patientAvatar()" />
                  <AvatarFallback class="bg-slate-900 text-white text-xl font-bold">
                    {{ patientInitials() }}
                  </AvatarFallback>
                </Avatar>
                <div>
                  <p class="text-sm font-bold text-slate-800">Foto do Paciente</p>
                  <p class="text-[11px] text-slate-500">
                    Origem atual: {{ patient.avatar_source || 'none' }}
                  </p>
                </div>
              </div>
              <div class="flex flex-wrap gap-2 md:ml-auto">
                <input
                  ref="avatarInput"
                  type="file"
                  accept="image/*"
                  class="hidden"
                  @change="handleAvatarFileChange"
                />
                <Button variant="outline" class="rounded-full" :disabled="isUploadingAvatar" @click="openAvatarPicker">
                  {{ isUploadingAvatar ? 'Enviando...' : 'Enviar Foto Manual' }}
                </Button>
                <Button variant="outline" class="rounded-full" :disabled="isRefreshingAvatar" @click="refreshAutoAvatar">
                  {{ isRefreshingAvatar ? 'Atualizando...' : 'Reprocessar Automático' }}
                </Button>
                <Button
                  v-if="patient.avatar_custom_url"
                  variant="outline"
                  class="rounded-full text-rose-600 border-rose-200 hover:bg-rose-50"
                  :disabled="isRefreshingAvatar"
                  @click="clearCustomAvatar"
                >
                  Remover Manual
                </Button>
              </div>
            </div>
          </div>
          <div class="grid md:grid-cols-2 gap-8">
            <div class="space-y-2"><Label class="ml-1 text-slate-500">Nome Completo</Label><Input v-model="patient.name" class="neu-input border-none" /></div>
            <div class="space-y-2"><Label class="ml-1 text-slate-500">CPF/CNPJ</Label><Input v-model="patient.cpf" class="neu-input border-none" /></div>
            <div class="space-y-2"><Label class="ml-1 text-slate-500">Telefone</Label><Input v-model="patient.phone" class="neu-input border-none" /></div>
            <div class="space-y-2"><Label class="ml-1 text-slate-500">E-mail</Label><Input v-model="patient.email" class="neu-input border-none" /></div>
          </div>
          <Separator class="opacity-30" />
          <div class="grid md:grid-cols-2 gap-8">
            <div class="space-y-2"><Label class="ml-1 text-slate-500">Modalidade</Label><Select v-model="patient.modality"><SelectTrigger class="neu-input border-none h-12"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="Particular">Particular</SelectItem><SelectItem value="Convênio">Convênio</SelectItem><SelectItem value="Social">Social</SelectItem></SelectContent></Select></div>
            <div class="space-y-2"><Label class="ml-1 text-slate-500">Recorrência</Label><Select v-model="patient.recurrence"><SelectTrigger class="neu-input border-none h-12"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="Semanal">Semanal</SelectItem><SelectItem value="Quinzenal">Quinzenal</SelectItem><SelectItem value="Mensal">Mensal</SelectItem></SelectContent></Select></div>
          </div>
          
          <!-- Horário Padrão da Consulta – Seletor Premium de Grade Semanal -->
          <div class="space-y-3 mt-2 p-4 rounded-2xl bg-slate-50/50 border border-slate-200/20">
            <div class="flex items-center justify-between">
              <Label class="text-sm font-bold text-slate-700">Horário Padrão da Consulta (Recorrente)</Label>
              <button
                v-if="selectedSlotLabel"
                type="button"
                @click="selectedDayOfWeek = ''; selectedTime = ''"
                class="text-[10px] font-black uppercase tracking-widest text-rose-500 hover:text-rose-700 transition-colors"
              >Limpar</button>
            </div>

            <div class="relative">
              <!-- Trigger -->
              <button
                type="button"
                @click="showAvailabilityPicker = !showAvailabilityPicker"
                :class="[
                  'w-full py-2.5 px-3 rounded-2xl transition-all text-left flex items-center justify-between text-xs font-bold text-slate-800 shadow-sm cursor-pointer group',
                  (!selectedSlotLabel && patient.active) 
                    ? 'bg-amber-50/50 border-2 border-amber-400 ring-4 ring-amber-400/20 animate-pulse' 
                    : 'bg-white border border-slate-200/50 hover:bg-slate-50/80'
                ]"
              >
                <span class="flex items-center gap-3">
                  <div :class="['w-10 h-10 rounded-xl flex items-center justify-center transition-all', selectedSlotLabel ? 'bg-emerald-500 text-white shadow-md shadow-emerald-500/20' : 'bg-slate-100 text-slate-400 group-hover:bg-slate-200']">
                    <CheckCircle2 v-if="selectedSlotLabel" class="w-5 h-5" />
                    <Calendar v-else class="w-5 h-5" />
                  </div>
                  <span class="flex flex-col gap-0.5">
                    <span v-if="selectedSlotLabel" class="text-slate-900 text-sm">{{ selectedSlotLabel }}</span>
                    <span v-else class="text-sm text-slate-600">Visualizar grade de horários livres</span>
                    <span v-if="selectedSlotLabel" class="text-[9px] font-black uppercase tracking-widest text-emerald-500">Horário Selecionado • Clique para alterar</span>
                    <span v-else class="text-[9px] font-black uppercase tracking-widest text-slate-400">Ver vagas na agenda do psicólogo</span>
                  </span>
                </span>
              </button>

              <!-- Floating Weekly Grid Popover -->
              <div
                v-if="showAvailabilityPicker"
                class="absolute left-0 top-full mt-2 z-50 bg-white border border-slate-200 shadow-2xl rounded-[2rem] p-4 w-[340px] sm:w-[460px] md:w-[500px] flex flex-col gap-3"
              >
                <!-- Header & Legend -->
                <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-2.5">
                  <span class="text-[11px] font-black text-slate-800 uppercase tracking-wider flex items-center gap-1.5">
                    <Calendar class="w-4 h-4 text-emerald-500" />
                    Grade de Disponibilidade
                  </span>
                  <div class="flex items-center gap-2 overflow-x-auto pb-1 no-scrollbar text-[9px] font-bold uppercase tracking-wider text-slate-500 select-none">
                    <div class="flex items-center gap-1 whitespace-nowrap"><span class="w-2 h-2 rounded bg-gradient-to-br from-emerald-400 to-emerald-600"></span> Livre</div>
                    <div class="flex items-center gap-1 whitespace-nowrap"><span class="w-2 h-2 rounded bg-gradient-to-br from-amber-400 to-amber-600"></span> Flexível</div>
                    <div class="flex items-center gap-1 whitespace-nowrap"><span class="w-2 h-2 rounded bg-slate-900"></span> Selecionado</div>
                  </div>
                </div>

                <!-- Weekly Time Grid -->
                <div class="bg-slate-50/50 rounded-[1.5rem] p-3 border border-slate-100 overflow-hidden">
                  <div class="overflow-x-auto overflow-y-auto no-scrollbar max-h-[280px] pr-1 pb-1">
                    <div class="grid grid-cols-[45px_repeat(7,1fr)] gap-1.5 text-center min-w-[340px]">
                      <!-- Column Headers -->
                      <div class="flex items-center justify-center sticky left-0 bg-slate-50/90 z-10"></div>
                      <div
                        v-for="day in workingDays"
                        :key="day.value"
                        class="py-1.5 rounded-xl bg-white border border-slate-100 text-[9px] font-black text-slate-600 uppercase tracking-widest sticky top-0 z-10 shadow-sm"
                      >{{ day.label }}</div>

                      <!-- Rows (Hours) -->
                      <template v-for="hour in workingHoursList" :key="hour">
                        <div class="flex items-center justify-end pr-2 text-[10px] font-black text-slate-400 sticky left-0 bg-slate-50/90 z-10">{{ hour }}</div>
                        <div v-for="day in workingDays" :key="day.value + '-' + hour" class="relative group">
                          <div
                            :class="getSlotClasses(day.value, hour)"
                            @click.stop="selectWeeklySlot(day.value, hour)"
                            :title="selectedDayOfWeek === day.value.toString() && selectedTime === hour ? 'Selecionado' : getWeeklySlotStatus(day.value, hour).label"
                          >
                            <CheckCircle2 v-if="selectedDayOfWeek === day.value.toString() && selectedTime === hour" class="w-4 h-4 text-emerald-400" />
                            <template v-else>
                              <Zap v-if="getWeeklySlotStatus(day.value, hour).status === 'free'" class="w-3.5 h-3.5 text-white/70" />
                              <Unlock v-else-if="getWeeklySlotStatus(day.value, hour).status === 'flexible'" class="w-3.5 h-3.5 text-white/70" />
                              <Lock v-else-if="getWeeklySlotStatus(day.value, hour).status === 'blocked'" class="w-3.5 h-3.5 text-white/70" />
                            </template>
                          </div>
                        </div>
                      </template>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
          
          <div class="space-y-4">
            <Label class="text-sm font-bold text-slate-700">Configurações de Faturamento</Label>
              <div class="grid md:grid-cols-2 gap-6">
                <div class="space-y-2">
                  <Label class="text-xs text-slate-500">Modalidade de Pagamento</Label>
                  <Select v-model="patient.payment_modality">
                    <SelectTrigger class="neu-input border-none h-12">
                      <SelectValue placeholder="Selecione a modalidade" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="por_sessao">Por Sessão</SelectItem>
                      <SelectItem value="pacote_mensal">Pacote Mensal</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div class="space-y-2">
                  <Label class="text-xs text-slate-500">Momento do Pagamento</Label>
                  <Select v-model="patient.payment_timing">
                    <SelectTrigger class="neu-input border-none h-12">
                      <SelectValue placeholder="Selecione o momento" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="apos_da_consulta">Pagar após a sessão</SelectItem>
                      <SelectItem value="antes_da_consulta">Pagar antes da sessão (Pré-pago)</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </div>

            <!-- Specific fields based on modality -->
            <div class="p-6 rounded-[2rem] bg-slate-50/50 border border-slate-200/20 space-y-6">
              <!-- Fields for Per Session -->
              <div v-if="patient.payment_modality === 'por_sessao'" class="grid md:grid-cols-2 gap-6 animate-in fade-in slide-in-from-top-2">
                <div class="space-y-2">
                  <Label class="text-xs text-slate-500">Valor Unitário por Sessão (R$)</Label>
                  <Input type="number" v-model.number="patient.value_per_session" placeholder="150.00" />
                </div>
              </div>

              <!-- Fields for Monthly Package -->
              <div v-if="patient.payment_modality === 'pacote_mensal'" class="grid grid-cols-1 gap-6 animate-in fade-in slide-in-from-top-2">
                <div class="space-y-2">
                  <Label class="text-xs text-slate-500">Valor Mensal Fixo (R$)</Label>
                  <Input type="number" v-model.number="patient.value_per_month" placeholder="870.00" />
                </div>
              </div>
              
              <div v-if="patient.payment_timing === 'antes_da_consulta'" class="p-3 rounded-2xl bg-amber-50 border border-amber-100/50 flex gap-3 items-start">
                  <span class="text-lg">🛡️</span>
                  <p class="text-[10px] text-amber-700 font-medium">
                    Monitoramento Ativo: O sistema solicitará o comprovante de pagamento antes de liberar o link da sessão ou confirmar o agendamento no portal do paciente.
                  </p>
              </div>
            </div>

            <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-t border-slate-200/20 pt-8">
              <Button 
                v-if="patient.active"
                @click="archivePatient" 
                :disabled="isUpdating" 
                variant="outline" 
                class="rounded-full border-rose-200 text-rose-600 hover:bg-rose-50 px-6 h-12 transition-all duration-300 w-full sm:w-auto flex items-center gap-2"
              >
                <Trash2 class="w-4 h-4" />
                Arquivar Paciente
              </Button>
              <Button 
                v-else
                @click="reactivatePatient" 
                :disabled="isUpdating" 
                variant="outline" 
                class="rounded-full border-emerald-200 text-emerald-600 hover:bg-emerald-50 px-6 h-12 transition-all duration-300 w-full sm:w-auto flex items-center gap-2"
              >
                <Undo2 class="w-4 h-4" />
                Desarquivar Paciente
              </Button>
              
              <Button @click="updatePatient" :disabled="isUpdating" class="rounded-full bg-slate-800 text-white px-10 h-12 shadow-md hover:bg-slate-700 hover:shadow-lg hover:-translate-y-px hover:scale-105 active:scale-95 transition-all duration-300 w-full sm:w-auto">
                <Spinner v-if="isUpdating" class="w-4 h-4 mr-2" />
                {{ isUpdating ? 'Rodando...' : 'Salvar Alterações' }}
              </Button>
            </div>
        </CardContent>
      </Card>

      <Card v-if="activeTab === 'evolution'" class="app-card-soft">
        <CardHeader class="border-b border-slate-200/20 pb-6 flex items-center gap-4">
          <div class="w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20 flex-shrink-0">
            <Sparkles class="w-6 h-6" />
          </div>
          <CardTitle class="text-2xl font-bold text-slate-800">Histórico de Evolução</CardTitle>
        </CardHeader>
        <CardContent class="space-y-8 pt-8">
          <div v-if="patient.active" class="space-y-8 animate-in fade-in duration-300">
            <div v-if="isPreConsultationContext" class="p-6 rounded-[2rem] bg-emerald-50/50 border border-emerald-100/70 space-y-4">
            <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p class="text-[10px] font-black uppercase tracking-widest text-emerald-700">Pré-consulta</p>
                <h4 class="text-lg font-bold text-emerald-900">Relatório inteligente da próxima sessão</h4>
                <p class="text-xs text-emerald-800/80 mt-1">Baseado no histórico clínico recente e contexto do paciente.</p>
              </div>
              <div class="flex gap-2 w-full sm:w-auto">
                <Button variant="outline" class="rounded-full w-full sm:w-auto" :disabled="isLoadingPreConsultation" @click="fetchPreConsultationReport(true)">
                  {{ isLoadingPreConsultation ? 'Atualizando...' : 'Regerar com IA' }}
                </Button>
                <Button v-if="preConsultationReport?.report_markdown" variant="outline" class="rounded-full w-full sm:w-auto" @click="exportPreConsultationReport">
                  Exportar .md
                </Button>
              </div>
            </div>

            <div v-if="preReportStatus === 'reused_last_week_no_consultation'" class="rounded-2xl border border-amber-200 bg-amber-50/80 px-4 py-3">
              <p class="text-[11px] font-semibold text-amber-800">Sem consulta na última semana: relatório anterior foi reaproveitado.</p>
            </div>

            <div v-if="preReportStatus === 'insufficient_context_first_session'" class="rounded-2xl border border-slate-200 bg-slate-50/90 px-4 py-3">
              <p class="text-[11px] font-semibold text-slate-700">Primeira sessão sem histórico: relatório inteligente não é gerado até existir contexto clínico.</p>
            </div>

            <div
              v-if="preReportStatus === 'failed_ai_unavailable' || preReportStatus === 'failed_generation'"
              class="rounded-2xl border border-rose-200 bg-rose-50/90 px-4 py-3"
            >
              <p class="text-[11px] font-semibold text-rose-700">
                {{ preReportMessage || 'Falha na geração da IA para este pré-relatório.' }}
              </p>
            </div>

            <div v-if="isLoadingPreConsultation" class="flex items-center justify-center py-8">
              <Spinner class="w-6 h-6 text-emerald-700" />
            </div>

            <div v-else-if="preConsultationReport?.report" class="grid md:grid-cols-2 gap-4">
              <div class="rounded-2xl bg-white/80 border border-emerald-100 p-4 md:col-span-2">
                <p class="text-[10px] font-black uppercase tracking-widest text-emerald-600 mb-2">Resumo Clínico</p>
                <p class="text-sm text-slate-700 leading-relaxed">{{ preConsultationReport.report.clinical_summary }}</p>
              </div>
              <div class="rounded-2xl bg-white/80 border border-emerald-100 p-4">
                <p class="text-[10px] font-black uppercase tracking-widest text-emerald-600 mb-2">Foco da Sessão</p>
                <ul class="list-disc pl-4 text-sm text-slate-700 space-y-1">
                  <li v-for="item in (preConsultationReport.report.session_focus || [])" :key="`focus-${item}`">{{ item }}</li>
                </ul>
              </div>
              <div class="rounded-2xl bg-white/80 border border-emerald-100 p-4">
                <p class="text-[10px] font-black uppercase tracking-widest text-emerald-600 mb-2">Alertas</p>
                <ul class="list-disc pl-4 text-sm text-slate-700 space-y-1">
                  <li v-for="item in (preConsultationReport.report.risk_alerts || [])" :key="`risk-${item}`">{{ item }}</li>
                </ul>
              </div>
            </div>
          </div>

          <div class="space-y-4">
            <div
              v-if="lastDraft && aiDraftMeta"
              class="space-y-3 rounded-[1.5rem] border border-amber-200/70 bg-amber-50/60 p-5"
            >
              <p class="text-[10px] font-black uppercase tracking-widest text-amber-700">Texto original (substituído)</p>
              <p class="text-sm text-slate-600 line-through whitespace-pre-wrap leading-relaxed">{{ lastDraft }}</p>
              <p class="text-[10px] font-black uppercase tracking-widest text-emerald-700 pt-1">Versão sugerida pela IA</p>
            </div>

            <div class="relative z-0 rounded-[1.5rem] border border-slate-200/60 bg-white/55 shadow-inner backdrop-blur-[1px] overflow-hidden">
              <div class="relative">
                <textarea
                  v-model="newNote"
                  class="w-full min-h-[150px] resize-none border-none bg-transparent p-6 pb-3 text-sm focus:bg-white/40 focus:ring-0 transition-all"
                  placeholder="O que evoluímos hoje?"
                ></textarea>
              </div>
              <VoiceDictationInput
                ref="dictationInputRef"
                v-model="newNote"
                preview-placeholder="Dite sua evolução"
                start-title="Iniciar ditado por voz"
              />
            </div>
            <div class="relative z-20 flex flex-col gap-3 lg:flex-row lg:justify-between lg:items-center">
              <div class="flex flex-col sm:flex-row gap-3">
                <HoverCard :open-delay="120">
                  <HoverCardTrigger asChild>
                    <span class="inline-flex">
                      <Button
                        @click="processWithAI"
                        :disabled="isImproveAIProcessing"
                        variant="outline"
                        :class="[
                          'rounded-full border-slate-200 text-slate-600 px-6 h-12 transition-all group w-full sm:w-auto',
                          isImproveAIBlockedByEmptyContent
                            ? 'opacity-50 cursor-not-allowed hover:bg-transparent hover:text-slate-600'
                            : 'hover:bg-slate-50 hover:text-slate-900'
                        ]"
                        :aria-disabled="isImproveWithAIDisabled"
                      >
                        <Spinner v-if="isProcessingAI" class="w-4 h-4 mr-2" />
                        <Sparkles v-else class="w-4 h-4 mr-2 text-amber-500 group-hover:scale-110 transition-transform" />
                        {{ isProcessingAI ? 'Processando...' : 'Melhorar com IA' }}
                      </Button>
                    </span>
                  </HoverCardTrigger>
                  <HoverCardContent side="top" align="start" class="w-[340px] rounded-2xl border border-slate-200 bg-white p-3 shadow-lg">
                    <p v-if="isImproveAIBlockedByEmptyContent" class="text-xs text-slate-600 leading-relaxed">
                      Este botão só fica habilitado quando houver conteúdo no campo "O que evoluímos hoje?".
                    </p>
                    <p v-else class="text-xs text-slate-600 leading-relaxed">
                      Reescreve sua anotação em linguagem clínica sem inventar fatos. Você pode revisar e ajustar antes de salvar.
                    </p>
                    <button
                      type="button"
                      class="mt-2 inline-flex items-center rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-[11px] font-semibold text-emerald-700 hover:bg-emerald-100 transition-colors"
                      @click="openEvolutionPromptManager"
                    >
                      Abrir prompt de evolução
                    </button>
                  </HoverCardContent>
                </HoverCard>

                <HoverCard :open-delay="120">
                  <HoverCardTrigger asChild>
                    <span class="inline-flex">
                      <Button
                        @click="generateTrackersWithAI"
                        :disabled="isGeneratingTrackers"
                        variant="outline"
                        class="rounded-full border-slate-200 text-slate-600 px-6 h-12 hover:bg-slate-50 hover:text-slate-900 transition-all group w-full sm:w-auto"
                      >
                        <Spinner v-if="isGeneratingTrackers" class="w-4 h-4 mr-2" />
                        <Sparkles v-else class="w-4 h-4 mr-2 text-emerald-500 group-hover:scale-110 transition-transform" />
                        {{ isGeneratingTrackers ? 'Gerando...' : 'Gerar Acompanhamentos IA' }}
                      </Button>
                    </span>
                  </HoverCardTrigger>
                  <HoverCardContent side="top" align="start" class="w-[300px] rounded-2xl border border-slate-200 bg-white p-3 shadow-lg">
                    <p class="text-xs text-slate-600 leading-relaxed">
                      Cria acompanhamentos sugeridos a partir da evolução atual para você revisar antes de salvar.
                    </p>
                  </HoverCardContent>
                </HoverCard>
              </div>
              <div class="flex flex-col sm:flex-row gap-3">
                <Button v-if="lastDraft" @click="revertAI" variant="outline" class="rounded-full border-slate-200 text-slate-500 px-6 h-12 hover:bg-slate-50 transition-all w-full sm:w-auto">
                  <Undo2 class="w-4 h-4 mr-2" />
                  Voltar alteração
                </Button>
                <Button @click="saveNote" :disabled="isSavingNote || !newNote.trim()" class="rounded-full bg-slate-800 text-white px-8 h-12 hover:bg-slate-700 hover:shadow-lg hover:-translate-y-px hover:scale-105 active:scale-95 transition-all duration-300 shadow-md w-full sm:w-auto">
                  <Spinner v-if="isSavingNote" class="w-4 h-4 mr-2" />
                  {{ isSavingNote ? 'Salvando...' : 'Registrar Evolução' }}
                </Button>
              </div>
            </div>
          </div>
          </div>
          <Separator v-if="patient.active" class="opacity-30" />
          <div class="flex flex-col gap-4">
            <div v-for="note in evolutionNotes" :key="note.id" class="p-6 rounded-[2rem] bg-white/40 border border-white/20 hover:bg-white/80 transition-all group shadow-sm hover:shadow-md">
              <div class="flex items-center gap-2 mb-3">
                <div class="w-2 h-2 rounded-full bg-slate-300"></div>
                <p class="text-[10px] font-black uppercase tracking-widest text-slate-400">{{ formatDate(note.date) }}</p>
              </div>
              <p class="text-sm text-slate-700 whitespace-pre-wrap leading-relaxed">{{ note.content }}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card v-if="activeTab === 'followups'" class="app-card-soft">
        <CardHeader class="border-b border-slate-200/20 pb-6">
          <div class="flex items-center gap-4">
            <div class="w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20 flex-shrink-0">
              <Zap class="w-6 h-6" />
            </div>
            <div>
              <CardTitle class="text-2xl font-bold text-slate-800">Acompanhamentos Terapêuticos</CardTitle>
              <CardDescription>Metas e combinados entre sessões com acompanhamento contínuo.</CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent class="space-y-8 pt-8">
          <div v-if="patient.active" class="p-6 rounded-[2rem] bg-white/50 border border-white/30 grid md:grid-cols-2 gap-4">
            <div class="space-y-2 md:col-span-2">
              <Label class="ml-1 text-slate-500">Título do acompanhamento</Label>
              <Input v-model="newTracker.title" placeholder="Ex: Registro diário de ansiedade" />
            </div>
            <div class="space-y-2 md:col-span-2">
              <Label class="ml-1 text-slate-500">Descrição</Label>
              <Input v-model="newTracker.description" placeholder="Detalhe o que deve ser monitorado" />
            </div>
            <div class="space-y-2">
              <Label class="ml-1 text-slate-500">Meta</Label>
              <Input v-model="targetValueInput" type="number" placeholder="7" />
            </div>
            <div class="space-y-2">
              <Label class="ml-1 text-slate-500">Unidade</Label>
              <Input v-model="newTracker.unit" placeholder="escala_0_10, litros, vezes..." />
            </div>
            <div class="space-y-2">
              <Label class="ml-1 text-slate-500">Frequência</Label>
              <Select v-model="newTracker.frequency">
                <SelectTrigger class="neu-input border-none h-12"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="diario">Diário</SelectItem>
                  <SelectItem value="semanal">Semanal</SelectItem>
                  <SelectItem value="quinzenal">Quinzenal</SelectItem>
                  <SelectItem value="mensal">Mensal</SelectItem>
                </SelectContent>
              </Select>
            </div>
	            <div class="flex items-end justify-end md:col-span-1">
	              <Button @click="createTracker" :disabled="isSavingTracker || !newTracker.title.trim()" class="rounded-full bg-slate-800 text-white px-8 h-11 w-full sm:w-auto shadow-md hover:bg-slate-700 hover:shadow-lg hover:-translate-y-px active:scale-95 transition-all duration-300">
                <Spinner v-if="isSavingTracker" class="w-4 h-4 mr-2" />
                {{ isSavingTracker ? 'Salvando...' : 'Criar Acompanhamento' }}
              </Button>
            </div>
          </div>

          <div v-if="isLoadingTrackers" class="flex justify-center py-12">
            <Spinner class="w-8 h-8 text-slate-900" />
          </div>

          <div v-else-if="trackers.length === 0" class="text-center py-16">
            <p class="text-slate-400 font-medium text-sm">Nenhum acompanhamento cadastrado.</p>
          </div>

          <div v-else class="flex flex-col gap-3">
            <div v-for="tracker in trackers" :key="tracker.id" class="p-5 rounded-[1.75rem] bg-white/60 border border-white/40 shadow-sm">
              <div class="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div>
                  <p class="text-sm font-bold text-slate-800">{{ tracker.title }}</p>
                  <p v-if="tracker.description" class="text-xs text-slate-500 mt-1">{{ tracker.description }}</p>
                  <div class="flex items-center gap-2 mt-2 text-[10px] uppercase font-black tracking-widest text-slate-400">
                    <span>{{ tracker.frequency || 'semanal' }}</span>
                    <span class="w-1 h-1 rounded-full bg-slate-300"></span>
                    <span>{{ tracker.status }}</span>
                    <span v-if="tracker.target_value !== null && tracker.target_value !== undefined" class="w-1 h-1 rounded-full bg-slate-300"></span>
                    <span v-if="tracker.target_value !== null && tracker.target_value !== undefined">
                      {{ tracker.current_value || 0 }} / {{ tracker.target_value }} {{ tracker.unit || '' }}
                    </span>
                  </div>
                </div>
                <div class="flex flex-wrap gap-2 justify-end">
                  <Button variant="outline" class="rounded-full h-8 px-3 text-[10px] font-black uppercase tracking-widest" @click="patchTracker(tracker.id, { current_value: Number(tracker.current_value || 0) + 1 })">
                    +1
                  </Button>
                  <Button v-if="tracker.status !== 'concluido'" variant="outline" class="rounded-full h-8 px-3 text-[10px] font-black uppercase tracking-widest" @click="patchTracker(tracker.id, { status: 'concluido' })">
                    Concluir
                  </Button>
                  <Button v-if="tracker.status === 'ativo'" variant="outline" class="rounded-full h-8 px-3 text-[10px] font-black uppercase tracking-widest" @click="patchTracker(tracker.id, { status: 'pausado' })">
                    Pausar
                  </Button>
                  <Button v-if="tracker.status === 'pausado'" variant="outline" class="rounded-full h-8 px-3 text-[10px] font-black uppercase tracking-widest" @click="patchTracker(tracker.id, { status: 'ativo' })">
                    Reativar
                  </Button>
                  <Button variant="outline" class="rounded-full h-8 px-3 text-[10px] font-black uppercase tracking-widest text-rose-600 border-rose-200 hover:bg-rose-50" @click="deleteTracker(tracker.id)">
                    Remover
                  </Button>
                </div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card v-if="activeTab === 'chat'" class="app-card-soft p-0 overflow-hidden" style="min-height: 400px">
        <PatientChat
          :patient-id="patient.id"
          :patient-name="patient.name" />
      </Card>

      <Card v-if="activeTab === 'finance'" class="app-card-soft">
        <CardHeader class="border-b border-slate-200/20 pb-6 flex items-center gap-4">
          <div class="w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20 flex-shrink-0">
            <Banknote class="w-6 h-6" />
          </div>
          <CardTitle class="text-2xl font-bold text-slate-800">Vida Financeira</CardTitle>
        </CardHeader>
        <CardContent class="space-y-4 pt-8">
           
           <!-- Dynamic Monthly Package Billing Preview -->
           <Card v-if="patient.payment_modality === 'pacote_mensal'" class="mb-8 border border-slate-200/40 bg-slate-50/50 rounded-[2rem] overflow-hidden">
             <CardHeader class="border-b border-slate-200/20 bg-paper-darker/30 p-6">
               <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                 <div>
                   <span class="text-[10px] font-black uppercase tracking-widest text-emerald-600 block mb-1">Preview de Faturamento</span>
                   <CardTitle class="text-xl font-bold text-slate-800">Fechamento do Pacote Mensal</CardTitle>
                 </div>
                 
                 <!-- Month Selector -->
                 <div class="flex items-center gap-3 bg-white px-4 py-2 rounded-full shadow-sm self-start sm:self-auto">
                   <Button variant="ghost" size="icon" @click="prevBillingMonth" class="h-8 w-8 rounded-full">
                     <ChevronLeft class="h-4 w-4" />
                   </Button>
                   <span class="text-sm font-bold text-slate-700 min-w-[120px] text-center capitalize">
                     {{ selectedBillingMonth.toLocaleDateString('pt-BR', { month: 'long', year: 'numeric' }) }}
                   </span>
                   <Button variant="ghost" size="icon" @click="nextBillingMonth" class="h-8 w-8 rounded-full">
                     <ChevronRight class="h-4 w-4" />
                   </Button>
                 </div>
               </div>
             </CardHeader>
             
             <CardContent class="p-6 sm:p-8 space-y-6">
               <!-- Parameter settings math display -->
               <div class="grid grid-cols-2 md:grid-cols-4 gap-4 p-5 rounded-2xl bg-white shadow-sm border border-slate-100">
                 <div class="space-y-1">
                   <p class="text-[10px] font-black uppercase tracking-widest text-slate-400">Valor do Pacote</p>
                   <p class="text-lg font-bold text-slate-800">R$ {{ (patient.value_per_month || 0).toFixed(2) }}</p>
                 </div>
                 <div class="space-y-1 border-l border-slate-100 pl-4">
                   <p class="text-[10px] font-black uppercase tracking-widest text-slate-400">Dia Recorrente</p>
                   <p class="text-md font-bold text-slate-700">
                     {{ patient.default_appointment ? WEEKDAYS_PT[patient.default_appointment.day_of_week] : 'Não definido' }}
                   </p>
                 </div>
                 <div class="space-y-1 border-l border-slate-100 pl-4">
                   <p class="text-[10px] font-black uppercase tracking-widest text-slate-400">Consultas no Mês</p>
                   <p class="text-lg font-bold text-slate-800">{{ occurrencesCount }}</p>
                 </div>
                 <div class="space-y-1 border-l border-slate-100 pl-4">
                   <p class="text-[10px] font-black uppercase tracking-widest text-slate-400">Valor por Consulta</p>
                   <p class="text-lg font-bold text-slate-800">R$ {{ sessionValueBase.toFixed(2) }}</p>
                 </div>
               </div>
               
               <div v-if="!patient.default_appointment" class="p-4 rounded-2xl bg-amber-50 border border-amber-200/50 flex gap-3">
                 <span class="text-lg">⚠️</span>
                 <p class="text-xs text-amber-800 font-medium">
                   Este paciente não possui um **Horário Padrão da Consulta (Recorrente)** definido. Para que o faturamento dinâmico funcione corretamente, configure o dia da semana recorrente na seção de dados gerais acima.
                 </p>
               </div>
   
               <!-- List of monthly sessions & cancellations -->
               <div v-if="patient.default_appointment" class="space-y-4">
                 <h4 class="text-sm font-bold text-slate-700">Fluxo de Consultas do Mês</h4>
                 
                 <div v-if="isLoadingBilling" class="flex justify-center py-6">
                   <Spinner class="w-6 h-6 text-slate-600" />
                 </div>
                 
                 <div v-else-if="monthAppointments.length === 0" class="text-center py-8 rounded-2xl bg-white/40 border border-slate-200/10">
                   <p class="text-xs text-slate-400 font-medium">Nenhuma consulta agendada ou registrada para este mês.</p>
                 </div>
                 
                 <div v-else class="space-y-3">
                   <div v-for="app in monthAppointments" :key="app.id" class="p-4 rounded-2xl bg-white border border-slate-100 shadow-sm flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                     <div class="flex items-center gap-3">
                       <!-- Status indicator -->
                        <div :class="['w-2 h-2 rounded-full', 
                          app.status === 'concluido' ? 'bg-emerald-500' : 
                          app.status === 'cancelado' ? 'bg-rose-500' : 'bg-amber-400']"></div>
                       <div>
                         <p class="text-sm font-bold text-slate-800">
                           {{ new Date(app.start_time).toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit', weekday: 'short' }) }} às {{ new Date(app.start_time).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) }}
                         </p>
                         <p class="text-[10px] text-slate-400 font-black uppercase tracking-widest mt-0.5">
                           {{ app.status === 'cancelado' ? `Cancelada ${app.cancelled_by === 'psychologist' ? 'pelo Terapeuta' : 'pelo Paciente'}` : `Status: ${app.status}` }}
                         </p>
                       </div>
                     </div>
                     
                     <div class="flex flex-wrap gap-2 items-center justify-end">
                       <!-- Cancelled state controls -->
                       <template v-if="app.status === 'cancelado'">
                         <span :class="['px-3 py-1 rounded-full text-[10px] font-black uppercase tracking-widest', 
                           app.is_justified ? 'bg-emerald-50 text-emerald-700 border border-emerald-200/50' : 'bg-rose-50 text-rose-700 border border-rose-200/50']">
                           {{ app.is_justified ? 'Falta Abonada (Desconto)' : 'Não Abonada (Cobrada)' }}
                         </span>
                         
                         <!-- Abono Manual Toggler (Bypass) -->
                         <Button :disabled="!patient.active" variant="outline" size="sm" @click="toggleAbono(app)" class="h-8 rounded-full px-4 text-xs">
                           {{ app.is_justified ? 'Cobrar Consulta' : 'Abonar Falta (Bypass)' }}
                         </Button>
                         
                         <Button :disabled="!patient.active" variant="ghost" size="sm" @click="restoreAppointment(app)" class="h-8 w-8 rounded-full p-0">
                           🔄
                         </Button>
                       </template>
                       
                       <!-- Scheduled state controls (Allow quick cancellation for testing/demo) -->
                       <template v-else>
                         <Button :disabled="!patient.active" variant="outline" size="sm" @click="cancelAppointmentWithDetails(app, 'psychologist')" class="h-8 rounded-full text-[10px] font-bold text-rose-600 border-rose-100 hover:bg-rose-50">
                           Cancelar (Psicólogo)
                         </Button>
                         <Button :disabled="!patient.active" variant="outline" size="sm" @click="cancelAppointmentWithDetails(app, 'patient')" class="h-8 rounded-full text-[10px] font-bold text-amber-600 border-amber-100 hover:bg-amber-50">
                           Cancelar (Paciente)
                         </Button>
                       </template>
                     </div>
                   </div>
                 </div>
               </div>
               
               <!-- Summary calculation preview -->
               <div v-if="patient.default_appointment" class="p-6 rounded-2xl bg-emerald-50/50 border border-emerald-100/50 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-6">
                 <div class="space-y-2">
                   <h5 class="text-sm font-bold text-emerald-950">Demonstrativo de Cálculo</h5>
                   <div class="space-y-1 text-xs text-emerald-800/90 leading-relaxed font-medium">
                     <p>Sessões previstas no mês: <strong>{{ occurrencesCount }}</strong> (R$ {{ sessionValueBase.toFixed(2) }} cada)</p>
                     <p>Sessões canceladas elegíveis para abono: <strong>{{ discountSessionsCount }}</strong></p>
                     <p v-if="discountSessionsCount > 0" class="text-rose-700">Desconto total acumulado: <strong>- R$ {{ totalDiscountValue.toFixed(2) }}</strong></p>
                   </div>
                 </div>
                 
                 <div class="text-left sm:text-right border-t sm:border-t-0 sm:border-l border-emerald-200/50 pt-4 sm:pt-0 sm:pl-6">
                   <p class="text-[10px] font-black uppercase tracking-widest text-emerald-700 mb-1">Total a Faturar</p>
                   <p class="text-3xl font-black text-emerald-900 leading-none">R$ {{ finalBillingValue.toFixed(2) }}</p>
                   <p class="text-[10px] text-emerald-600 font-bold mt-2">ℹ️ Faturamento dinâmico de calendário</p>
                 </div>
               </div>
             </CardContent>
           </Card>
 
           <div v-if="isLoadingFinance" class="flex justify-center py-12"><Spinner class="w-8 h-8 text-slate-900" /></div>
           <div v-else-if="financialRecords.length === 0" class="text-center py-20">
              <p class="text-slate-400 font-medium text-sm">Nenhum lançamento registrado.</p>
           </div>
	           <div v-for="record in financialRecords" :key="record.id" class="flex flex-col gap-3 sm:flex-row sm:justify-between sm:items-center p-6 rounded-[2rem] bg-white/40 border border-white/20 hover:bg-white/80 transition-all shadow-sm">
             <div class="flex items-center gap-4">
                <div :class="['w-10 h-10 rounded-2xl flex items-center justify-center shadow-sm', record.type === 'receita' ? 'bg-emerald-100 text-emerald-600' : 'bg-red-100 text-red-600']">
                  {{ record.type === 'receita' ? '↑' : '↓' }}
                </div>
                <div>
                  <p class="text-md font-bold text-slate-800">{{ record.description }}</p>
                  <p class="text-[10px] text-slate-400 font-black uppercase tracking-widest">{{ formatDate(record.date) }}</p>
                </div>
             </div>
             <p :class="['text-lg font-bold', record.type === 'receita' ? 'text-emerald-600' : 'text-red-600']">R$ {{ record.amount.toFixed(2) }}</p>
           </div>
        </CardContent>
      </Card>

      <Card v-if="activeTab === 'docs'" class="app-card-soft">
        <CardHeader class="border-b border-slate-200/20 pb-6">
          <div class="flex items-center gap-4">
            <div class="w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20 flex-shrink-0">
              <FileText class="w-6 h-6" />
            </div>
            <div>
              <CardTitle class="text-2xl font-bold text-slate-800">Contrato Terapêutico</CardTitle>
              <CardDescription class="text-slate-500 mt-1">Acordo formal de prestação de serviço.</CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent class="space-y-6 pt-8">
          <div class="p-6 rounded-[1.5rem] bg-white/20 border-none shadow-inner mb-6">
            <p class="text-xs text-slate-600 leading-relaxed">
              <strong>Instruções:</strong> Este documento formaliza nossa parceria de trabalho. Leia atentamente e dê seu aceite em cada cláusula. Após todos os itens aceitos, o contrato será dado como **Assinado**.
            </p>
          </div>
          
          <Accordion type="single" collapsible class="w-full flex flex-col gap-3">
            <AccordionItem v-for="(section, idx) in contractTemplate" :key="idx" :value="'item-' + idx" 
              :class="['border-none rounded-[1.5rem] px-5 py-2 transition-all shadow-sm', isSectionAccepted(idx) ? 'bg-emerald-50/60' : 'bg-white/40 hover:bg-white/60']">
              <AccordionTrigger class="hover:no-underline py-3">
                <div class="flex items-center gap-4 w-full text-left">
                  <div :class="['w-8 h-8 rounded-full flex items-center justify-center transition-all', isSectionAccepted(idx) ? 'bg-emerald-500 text-white shadow-lg shadow-emerald-500/20' : 'bg-white text-slate-400 shadow-sm']">
                    <CheckCircle2 v-if="isSectionAccepted(idx)" class="w-4 h-4" />
                    <span v-else class="text-[10px] font-black">{{ idx + 1 }}</span>
                  </div>
                  <span :class="['font-bold text-sm transition-colors', isSectionAccepted(idx) ? 'text-emerald-900' : 'text-slate-700']">
                    {{ section.title }}
                  </span>
                </div>
              </AccordionTrigger>
              <AccordionContent class="pt-4 pb-6 px-1">
                <div class="prose prose-sm text-slate-600 mb-8 whitespace-pre-wrap leading-relaxed text-[13px] bg-white/30 p-6 rounded-2xl border border-white/20 shadow-inner">
                  {{ section.content }}
                </div>
                <div class="flex items-center space-x-3 p-5 rounded-[1.25rem] bg-white border-none shadow-md transition-all hover:bg-slate-50">
                  <Checkbox 
                    :id="'check-' + idx" 
                    :checked="isSectionAccepted(idx)"
                    @update:checked="toggleAcceptance(idx)"
                    :disabled="isAccepting || !patient.active"
                    class="rounded-md border-slate-200"
                  />
                  <Label :for="'check-' + idx" class="text-xs font-bold cursor-pointer leading-tight text-slate-600">
                    Confirmo o aceite desta cláusula
                  </Label>
                </div>
              </AccordionContent>
            </AccordionItem>
          </Accordion>

          <div v-if="contractTemplate.length === 0" class="text-center py-20 bg-white/20 border-2 border-dashed border-slate-200 rounded-[2.5rem]">
            <p class="text-sm text-slate-400 mb-4">Nenhum modelo de contrato definido.</p>
            <Button variant="outline" @click="router.push('/settings')" class="rounded-full px-6 bg-white border-none shadow-sm">Configurar agora</Button>
          </div>
        </CardContent>
      </Card>
    </div>
  </div>
</template>
