<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, computed } from 'vue'
import { getLocalTimeZone, parseDate, today } from "@internationalized/date"
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Calendar } from '@/components/ui/calendar'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Spinner } from '@/components/ui/spinner'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { LayoutDashboard, Sparkles, XCircle, ChevronDown, ChevronUp, ChevronLeft, ChevronRight, Building2, Monitor } from 'lucide-vue-next'
import TimelineWidget from '@/components/agenda/TimelineWidget.vue'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { toast } from '@/components/ui/sonner'
import { useAIAssistantTasks } from '@/composables/useAIAssistantTasks'
import { resolveAvatarUrl, avatarInitials } from '@/lib/avatar'
import {
  APP_STORAGE_KEYS,
  getSessionValue,
  migrateLocalToSession,
  setSessionValue,
} from '@/services/clientStorage'

const route = useRoute()
const router = useRouter()
useAuth()
const selectedDate = ref<any>(today(getLocalTimeZone()))
const appointments = ref<any[]>([])
const patients = ref<any[]>([])
const isLoading = ref(false)
const isScheduling = ref(false)
const isScheduleDialogOpen = ref(false)
const appointmentMode = ref<'online' | 'presencial' | 'hybrid'>('hybrid')
const weekOffset = ref(0)
const isCalendarExpanded = ref(false)
const { createTask, updateTask, registerTaskRequest, clearTaskRequest } = useAIAssistantTasks()
const LAST_APPOINTMENT_TYPE_TTL_MS = 1000 * 60 * 60 * 12

const scheduleForm = ref({
  patient_id: '',
  start_time: '',
  type: getSessionValue(APP_STORAGE_KEYS.lastAppointmentType) || migrateLocalToSession(APP_STORAGE_KEYS.lastAppointmentType) || 'Presencial',
  notes: ''
})

const normalizeAppointmentMode = (mode: string | null | undefined): 'online' | 'presencial' | 'hybrid' => {
  const normalized = (mode || '').trim().toLowerCase()
  if (normalized === 'online' || normalized === 'presencial' || normalized === 'hybrid') return normalized
  return 'hybrid'
}

const normalizeAppointmentType = (type: string | null | undefined): 'Online' | 'Presencial' => {
  const normalized = (type || '').trim().toLowerCase()
  if (normalized === 'online') return 'Online'
  return 'Presencial'
}

const getTypeForCurrentMode = () => {
  if (appointmentMode.value === 'online') return 'Online'
  if (appointmentMode.value === 'presencial') return 'Presencial'
  return normalizeAppointmentType(scheduleForm.value.type)
}

	const showTypeSelector = computed(() => appointmentMode.value === 'hybrid')

	const getSelectedDateParts = (value: any): { year: number; month: number; day: number } | null => {
	  if (!value || typeof value !== 'object') return null
	  const year = Number((value as any).year)
	  const month = Number((value as any).month)
	  const day = Number((value as any).day)
	  if (!Number.isFinite(year) || !Number.isFinite(month) || !Number.isFinite(day)) return null
	  return { year, month, day }
	}

	const toSafeJsDate = (value: any): Date | null => {
	  const parts = getSelectedDateParts(value)
	  if (!parts) return null
	  const js = new Date(parts.year, parts.month - 1, parts.day)
	  return Number.isFinite(js.getTime()) ? js : null
	}

	const fetchAppointments = async () => {
	  const dateStr = selectedDate.value?.toString?.()
	  if (!dateStr) {
	    appointments.value = []
	    return
	  }
	  try {
	    isLoading.value = true
	    appointments.value = await api.get(`/appointments?date=${dateStr}`)
	  } catch (error) {
	    console.error('Failed to fetch appointments:', error)
	  } finally {
	    isLoading.value = false
  }
}

const appointmentMarkers = ref<Record<string, Array<{status: string}>>>({})

const STATUS = {
  CONFIRMED: 'confirmed',
  PENDING: 'pending_confirmation',
  CANCELED: 'canceled',
  COMPLETED: 'completed',
  NOSHOW: 'noshow',
  PAID: 'pago'
} as const

const normalizeStatus = (status: string) => (status || '').toLowerCase().trim()

const getStatusDotColor = (status: string) => {
  switch(normalizeStatus(status)) {
    case STATUS.CONFIRMED: return '#10b981'
    case STATUS.PENDING: return '#f59e0b'
    case STATUS.CANCELED: return '#f87171'
    case STATUS.COMPLETED: return '#64748b'
    case STATUS.NOSHOW: return '#94a3b8'
    case STATUS.PAID: return '#059669'
    default: return '#64748b'
  }
}

const toDateKey = (value: any): string => {
  if (!value) return ''

  if (typeof value === 'string') {
    const match = value.match(/\d{4}-\d{2}-\d{2}/)
    return match?.[0] || ''
  }

  if (value instanceof Date) {
    const y = value.getFullYear()
    const m = String(value.getMonth() + 1).padStart(2, '0')
    const d = String(value.getDate()).padStart(2, '0')
    return `${y}-${m}-${d}`
  }

  const parts = getSelectedDateParts(value)
  if (parts) {
    return `${parts.year}-${String(parts.month).padStart(2, '0')}-${String(parts.day).padStart(2, '0')}`
  }

  if (typeof value?.toString === 'function') {
    const raw = String(value.toString())
    const match = raw.match(/\d{4}-\d{2}-\d{2}/)
    return match?.[0] || ''
  }

  return ''
}

	const fetchMonthAppointments = async () => {
	    try {
	        const parts = getSelectedDateParts(selectedDate.value)
	        if (!parts) return
	        const year = parts.year
	        const month = parts.month
	        
	        const start_date = `${year}-${String(month).padStart(2, '0')}-01`
	        const lastDay = new Date(year, month, 0).getDate() 
	        const end_date = `${year}-${String(month).padStart(2, '0')}-${lastDay}`

        const data = await api.get('/appointments', { params: { start_date, end_date } })
        
        const map: Record<string, Array<{status: string}>> = {}
        data.forEach((app: any) => {
             const d = toDateKey(app.start_time)
             if (!d) return
             if (!map[d]) map[d] = []
             map[d].push({ status: app.status })
        })
        appointmentMarkers.value = map
    } catch (error) {
        console.error('Failed to fetch month appointments:', error)
    }
}

const hasAppointments = (date: any) => {
  const dateStr = toDateKey(date)
  return (appointmentMarkers.value[dateStr]?.length || 0) > 0
}

const getAppointmentsForDate = (date: any) => {
  const dateStr = toDateKey(date)
  return appointmentMarkers.value[dateStr] || []
}

const getCollapsedDayMarkers = (isoDate: string) => {
  const dayAppointments = appointmentMarkers.value[isoDate] || []
  return dayAppointments.slice(0, 3).map((appointment) => {
    const status = normalizeStatus(appointment.status)
    return {
      status,
      color: getStatusDotColor(status),
    }
  })
}

const fetchPatients = async () => {
  try {
    patients.value = await api.get('/patients')
  } catch (error) {
    console.error('Failed to fetch patients:', error)
  }
}

const fetchPsychologistSettings = async () => {
  try {
    const data = await api.get('/psychologists/settings')
    appointmentMode.value = normalizeAppointmentMode(data?.appointment_mode)
    scheduleForm.value.type = getTypeForCurrentMode()
  } catch (error) {
    console.error('Failed to fetch psychologist settings:', error)
  }
}

const handleCreateAppointment = async () => {
  if (!scheduleForm.value.patient_id || !scheduleForm.value.start_time) return
  try {
    isScheduling.value = true
    const dateStr = selectedDate.value.toString()
    const startTime = `${dateStr}T${scheduleForm.value.start_time}:00`
    const resolvedType = getTypeForCurrentMode()
    
    if (showTypeSelector.value) {
      setSessionValue(APP_STORAGE_KEYS.lastAppointmentType, resolvedType, LAST_APPOINTMENT_TYPE_TTL_MS)
    }
    
    await api.post('/appointments', {
      patient_id: scheduleForm.value.patient_id,
      start_time: startTime,
      type: resolvedType,
      notes: scheduleForm.value.notes
    })
    
    await fetchAppointments()
    await fetchMonthAppointments()
    isScheduleDialogOpen.value = false
    scheduleForm.value = { patient_id: '', start_time: '', type: resolvedType, notes: '' }
  } catch (error) {
    console.error('Failed to create appointment:', error)
  } finally {
    isScheduling.value = false
  }
}

const updatingId = ref<string | null>(null)
const handleUpdateStatus = async (appointmentId: string, newStatus: string) => {
  try {
    updatingId.value = appointmentId
    await api.patch(`/appointments/${appointmentId}`, null, { params: { status: newStatus } })
    await fetchAppointments()
    await fetchMonthAppointments()
  } catch (error) {
    console.error('Failed to update appointment status:', error)
  } finally {
    updatingId.value = null
  }
}

const getStatusBadgeClass = (status: string) => {
  switch(normalizeStatus(status)) {
    case STATUS.PAID: return 'bg-emerald-100 text-emerald-700'
    case STATUS.CONFIRMED: return 'bg-emerald-100 text-emerald-700'
    case STATUS.CANCELED: return 'bg-red-100 text-red-700'
    case STATUS.NOSHOW: return 'bg-amber-100 text-amber-700'
    case STATUS.PENDING: return 'bg-amber-50 text-amber-700'
    case STATUS.COMPLETED: return 'bg-slate-100 text-slate-700'
    default: return 'bg-slate-100 text-slate-600'
  }
}

const getStatusLabel = (status: string) => {
  switch(normalizeStatus(status)) {
    case STATUS.PAID: return 'Pago'
    case STATUS.CONFIRMED: return 'Confirmado'
    case STATUS.CANCELED: return 'Cancelado'
    case STATUS.NOSHOW: return 'Faltou'
    case STATUS.PENDING: return 'Pendente'
    case STATUS.COMPLETED: return 'Concluído'
    default: return status
  }
}
const formatTime = (isoString: string) => {
  const d = new Date(isoString)
  return d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
}

const getAppointmentTypeIcon = (type: string) => {
  return normalizeAppointmentType(type) === 'Online' ? Monitor : Building2
}

const getErrorMessage = (error: unknown) => {
    const fallback = 'Não foi possível concluir a tarefa.'
    if (!error || typeof error !== 'object') return fallback
    const message = (error as any)?.response?.data?.detail || (error as any)?.message
    return typeof message === 'string' && message.trim().length > 0 ? message : fallback
}

const isAbortError = (error: unknown) => {
  if (!error || typeof error !== 'object') return false
  const name = String((error as any)?.name || '')
  const message = String((error as any)?.message || '').toLowerCase()
  return name === 'AbortError' || message.includes('aborted') || message.includes('cancel')
}

const isTimeoutAbortError = (error: unknown) => {
  if (!error || typeof error !== 'object') return false
  const message = String((error as any)?.message || '').toLowerCase()
  return message.includes('timeout')
}

const sendAiNegotiation = async (app: any) => {
    const patientName = app.patient_name || 'paciente'
    const task = createTask({
        type: 'reschedule_negotiation',
        title: `Negociar novo horário com ${patientName}`,
        patientName,
        appointmentId: app.id,
        latestUpdate: 'Solicitação recebida. Preparando mensagem de negociação.',
    })
    updateTask(task.id, {
        status: 'in_progress',
        latestUpdate: 'IA analisando agenda e iniciando contato com o paciente.',
    })
    const controller = new AbortController()
    registerTaskRequest(task.id, controller)
    try {
        const response: any = await api.post('/chat/', {
            message: `Negocie um novo horário por mensagem para ${patientName}, com base na minha agenda atual. Antes de confirmar, pergunte para mim qual opção prefiro entre os horários disponíveis.`
        }, {
            signal: controller.signal,
        })
        const summary = String(response?.response || '').trim() || 'Negociação iniciada pela IA.'
        updateTask(task.id, {
            status: 'completed',
            latestUpdate: 'Negociação encerrada. Resultado disponível.',
            summary,
        })
        toast.success('IA acionada para preparar o reagendamento.')
        if (response?.response) {
            toast.info(response.response.slice(0, 120))
        }
    } catch (e) {
        console.error('Failed to request AI negotiation', e)
        if (isAbortError(e)) {
          if (isTimeoutAbortError(e)) {
            toast.error('A solicitação da IA excedeu o tempo limite.')
            return
          }
          updateTask(task.id, {
            status: 'canceled',
            latestUpdate: 'Negociação cancelada manualmente.',
            summary: 'Execução interrompida antes da conclusão.',
          })
          toast.info('Negociação da IA cancelada.')
          return
        }
        updateTask(task.id, {
            status: 'failed',
            latestUpdate: 'Falha ao negociar novo horário.',
            summary: getErrorMessage(e),
        })
        toast.error('Falha ao acionar a IA para reagendamento.')
    } finally {
        clearTaskRequest(task.id)
    }
}

const sendAiCancelOnly = async (app: any) => {
    const patientName = app.patient_name || 'paciente'
    const task = createTask({
        type: 'cancel_now_reschedule_later',
        title: `Cancelar agora e remarcar depois com ${patientName}`,
        patientName,
        appointmentId: app.id,
        latestUpdate: 'Solicitação recebida. Iniciando cancelamento.',
    })
    updateTask(task.id, {
        status: 'in_progress',
        latestUpdate: 'IA enviando aviso de cancelamento ao paciente.',
    })
    const controller = new AbortController()
    registerTaskRequest(task.id, controller)
    try {
        const response: any = await api.post('/chat/', {
            message: `Cancele a consulta de ${patientName} agora e informe que vamos tratar da remarcação depois.`
        }, {
            signal: controller.signal,
        })
        await handleUpdateStatus(app.id, STATUS.CANCELED)
        const summary = String(response?.response || '').trim() || 'Cancelamento comunicado pela IA.'
        updateTask(task.id, {
            status: 'completed',
            latestUpdate: 'Cancelamento concluído. Remarcação ficará pendente.',
            summary,
        })
        toast.success('Solicitação de cancelamento enviada para a IA.')
    } catch (e) {
        console.error('Failed to request AI cancel', e)
        if (isAbortError(e)) {
          if (isTimeoutAbortError(e)) {
            toast.error('A solicitação da IA excedeu o tempo limite.')
            return
          }
          updateTask(task.id, {
            status: 'canceled',
            latestUpdate: 'Cancelamento interrompido manualmente.',
            summary: 'Execução interrompida antes da conclusão.',
          })
          toast.info('Cancelamento da IA interrompido.')
          return
        }
        updateTask(task.id, {
            status: 'failed',
            latestUpdate: 'Falha ao processar cancelamento.',
            summary: getErrorMessage(e),
        })
        toast.error('Falha ao acionar a IA para cancelamento.')
    } finally {
        clearTaskRequest(task.id)
    }
}

const openPreConsultation = (app: any) => {
    if (!app.patient_id) return
    router.push({
        path: `/patients/${app.patient_id}`,
        query: { tab: 'evolution', context: 'pre-consulta', appointment_id: app.id }
    })
}

const monthYearFormatter = new Intl.DateTimeFormat('pt-BR', { month: 'long', year: 'numeric' })
const weekdayFormatter = new Intl.DateTimeFormat('pt-BR', { weekday: 'short' })

	const selectedDateDescription = computed(() => {
	  const js = toSafeJsDate(selectedDate.value)
	  if (!js) return 'sem data selecionada'
	  return js.toLocaleDateString('pt-BR', { day: '2-digit', month: 'long' })
	})
	
	const selectedDateMonthYear = computed(() => {
	  const js = toSafeJsDate(selectedDate.value)
	  if (!js) return ''

	  const dateToFormat = new Date(js)
	  if (!isCalendarExpanded.value && weekOffset.value !== 0) {
	    dateToFormat.setDate(dateToFormat.getDate() + (weekOffset.value * 7))
	  }
	  
	  const label = monthYearFormatter.format(dateToFormat)
	  return label.charAt(0).toUpperCase() + label.slice(1)
	})

const isSelectedToday = computed(() => selectedDate.value?.toString?.() === today(getLocalTimeZone()).toString())
const goToToday = () => {
  selectedDate.value = today(getLocalTimeZone())
  weekOffset.value = 0
}

const navigateWeek = (direction: number) => {
  weekOffset.value += direction
}

let wheelGestureReleaseTimer: ReturnType<typeof setTimeout> | null = null
const wheelGestureLocked = ref(false)

const handleWheel = (e: WheelEvent) => {
  const isHorizontalGesture = Math.abs(e.deltaX) >= Math.abs(e.deltaY) && Math.abs(e.deltaX) > 4
  if (!isHorizontalGesture) return

  if (!wheelGestureLocked.value) {
    navigateWeek(e.deltaX > 0 ? 1 : -1)
    wheelGestureLocked.value = true
  }

  if (wheelGestureReleaseTimer) clearTimeout(wheelGestureReleaseTimer)
  wheelGestureReleaseTimer = setTimeout(() => {
    wheelGestureLocked.value = false
    wheelGestureReleaseTimer = null
  }, 220)
}

const startOfWeekMonday = (date: Date) => {
  const copy = new Date(date)
  const mondayOffset = (copy.getDay() + 6) % 7
  copy.setDate(copy.getDate() - mondayOffset)
  return copy
}

const collapsedWeekDays = computed(() => {
  const selected = selectedDate.value
  if (!selected) return []

  // Base day for week calculation is either the selected date or a date shifted by weekOffset
  const baseDate = new Date(selected.year, selected.month - 1, selected.day)
  baseDate.setDate(baseDate.getDate() + (weekOffset.value * 7))
  
  const weekStart = startOfWeekMonday(baseDate)

  return Array.from({ length: 7 }, (_, idx) => {
    const dayDate = new Date(weekStart)
    dayDate.setDate(weekStart.getDate() + idx)
    const iso = `${dayDate.getFullYear()}-${String(dayDate.getMonth() + 1).padStart(2, '0')}-${String(dayDate.getDate()).padStart(2, '0')}`
    const weekDay = weekdayFormatter
      .format(dayDate)
      .replace('.', '')
      .trim()
      .slice(0, 3)
      .toUpperCase()
    const isToday = dayDate.toDateString() === new Date().toDateString()
    const isSelected = iso === selectedDate.value.toString()
    const markers = getCollapsedDayMarkers(iso)
    const hasApps = markers.length > 0
    return {
      iso,
      day: dayDate.getDate(),
      weekDay,
      isToday,
      isSelected,
      hasApps,
      markers,
    }
  })
})

	const selectCollapsedDay = (isoDate: string) => {
	  selectedDate.value = parseDate(isoDate)
	  weekOffset.value = 0
	}

onMounted(() => {
  fetchPsychologistSettings()
  fetchAppointments()
  fetchMonthAppointments()
  fetchPatients()
  if (route.query.action === 'schedule' && route.query.patient_id) {
    scheduleForm.value.patient_id = route.query.patient_id as string
    isScheduleDialogOpen.value = true
  }
})

// --- Magnetic Tooltip Logic ---
const tooltipX = ref(0)
const tooltipY = ref(0)
const tooltipVisible = ref(false)
const tooltipText = ref('')

const updateMousePos = (e: MouseEvent) => {
  let x = e.clientX + 12
  let y = e.clientY + 12
  
  // Bounds checking to keep it on screen
  const pad = 10
  const estimatedWidth = 140
  if (x + estimatedWidth > window.innerWidth - pad) {
    x = e.clientX - estimatedWidth - 12
  }
  
  tooltipX.value = x
  tooltipY.value = y
}

onMounted(() => {
  window.addEventListener('mousemove', updateMousePos)
})

onUnmounted(() => {
  window.removeEventListener('mousemove', updateMousePos)
  if (wheelGestureReleaseTimer) {
    clearTimeout(wheelGestureReleaseTimer)
    wheelGestureReleaseTimer = null
  }
})

watch(tooltipVisible, (visible) => {
  if (!visible) {
    // Optional: reset pos or handle hide logic
  }
})

// -----------------------------

const patientMap = computed(() => {
  const map: Record<string, any> = {}
  patients.value.forEach(p => {
    map[p.id] = p
  })
  return map
})

	watch(selectedDate, (newDate, oldDate) => {
	    fetchAppointments()
	    const newParts = getSelectedDateParts(newDate)
	    const oldParts = getSelectedDateParts(oldDate)
	    if (!oldParts || !newParts || newParts.month !== oldParts.month || newParts.year !== oldParts.year) {
	        fetchMonthAppointments()
	    }
	    // When a date changes, the compact week view should follow the selection.
	    weekOffset.value = 0
	})

// Reset week offset when calendar expands/collapses to avoid confusion
watch(isCalendarExpanded, () => {
  weekOffset.value = 0
})
</script>

<template>
  <main class="flex-1 flex flex-col gap-6 w-full">
    <header class="app-header">
      <div>
        <h2 class="app-title text-slate-900">Agenda</h2>
        <p class="app-subtitle">Bem-vindo de volta.</p>
      </div>

      <Dialog v-model:open="isScheduleDialogOpen">
        <DialogTrigger asChild>
          <Button variant="neu" class="rounded-full px-6 w-full sm:w-auto bg-slate-900 text-white hover:bg-slate-800 hover:scale-105 active:scale-95 transition-all duration-300 shadow-lg" @click="isScheduleDialogOpen = true">Novo Agendamento</Button>
        </DialogTrigger>
        <DialogContent class="sm:max-w-[425px] rounded-[2rem] neu-card border-none bg-paper">
          <DialogHeader>
            <DialogTitle>Novo Agendamento</DialogTitle>
            <DialogDescription>Selecione o paciente e o horário para a sessão.</DialogDescription>
          </DialogHeader>
          <div class="grid gap-4 py-4">
            <div class="grid gap-2">
              <Label>Paciente</Label>
              <Select v-model="scheduleForm.patient_id">
                <SelectTrigger class="rounded-xl border-none neu-input"><SelectValue placeholder="Escolha um paciente" /></SelectTrigger>
                <SelectContent>
                  <SelectItem v-for="p in patients" :key="p.id" :value="p.id">{{ p.name }}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div class="grid grid-cols-1 gap-4" :class="{ 'sm:grid-cols-2': showTypeSelector }">
              <div class="grid gap-2">
                <Label for="time">Horário</Label>
                <Input id="time" v-model="scheduleForm.start_time" type="time" class="rounded-xl border-none neu-input" />
              </div>
              <div v-if="showTypeSelector" class="grid gap-2">
                <Label>Tipo</Label>
                <Select v-model="scheduleForm.type">
                  <SelectTrigger class="rounded-xl border-none neu-input"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="Presencial">Presencial</SelectItem>
                    <SelectItem value="Online">Online</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button type="submit" @click="handleCreateAppointment" :disabled="isScheduling || !scheduleForm.patient_id || !scheduleForm.start_time" class="rounded-full w-full bg-slate-900 transition-all active:scale-95 shadow-lg">
              <Spinner v-if="isScheduling" class="w-4 h-4 mr-2" />
              {{ isScheduling ? 'Agendando...' : 'Confirmar' }}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </header>

    <div class="agenda-layout grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_280px] xl:grid-cols-[minmax(0,1fr)_300px] gap-4 px-4 md:px-0 items-start">
      <aside class="agenda-sidebar lg:order-2 flex flex-col gap-3 lg:sticky lg:top-3 self-start w-full">
        <Card class="calendar-sidebar-card agenda-sidebar-card rounded-[1.5rem] border-none shadow-none bg-paper overflow-hidden animate-fade-in-up flex flex-col lg:h-[calc(100vh-108px)]">
          <div class="w-full border-b border-slate-200/30 px-3 py-2 bg-white/40 backdrop-blur-md">
            <div class="flex items-center justify-between gap-2">
              <button
                class="inline-flex items-center gap-1.5 text-left text-[14px] font-black text-slate-900 tracking-tight"
                @click="isCalendarExpanded = !isCalendarExpanded"
              >
                <span>{{ selectedDateMonthYear }}</span>
                <component :is="isCalendarExpanded ? ChevronUp : ChevronDown" class="w-3.5 h-3.5 text-slate-500" />
              </button>
              <Button
                v-if="!isSelectedToday"
                variant="neu"
                class="rounded-full h-6 px-2 bg-slate-900 text-white shadow-md hover:bg-slate-800 transition-colors"
                @click="goToToday"
              >
                <span class="text-[10px] font-bold">Hoje</span>
              </Button>
            </div>
          </div>

          <CardContent class="p-2 w-full max-w-none shrink-0">
            <div v-if="!isCalendarExpanded" class="space-y-1.5">
              <div class="grid grid-cols-7 gap-0.5 w-full px-1">
                <div
                  v-for="weekDay in collapsedWeekDays"
                  :key="`weekday-${weekDay.iso}`"
                  class="text-center text-[8px] font-black uppercase tracking-[0.14em] text-slate-400"
                >
                  {{ weekDay.weekDay }}
                </div>
              </div>
                <div class="relative flex items-center group/nav w-full">
                  <button 
                    class="absolute top-1/2 -translate-y-1/2 -left-2 z-10 p-1.5 opacity-0 group-hover/nav:opacity-100 transition-all text-slate-400 hover:text-slate-900 hover:scale-110 active:scale-95 bg-white/80 backdrop-blur-sm rounded-full shadow-sm"
                    @click="navigateWeek(-1)"
                  >
                    <ChevronLeft class="w-3.5 h-3.5" />
                  </button>
                  
                  <div 
                    class="flex-1 overflow-hidden h-7 select-none px-1"
                    @wheel.prevent="handleWheel"
                  >
                    <div class="grid grid-cols-7 gap-0.5 w-full h-full transition-transform duration-300">
                      <button
                        v-for="day in collapsedWeekDays"
                        :key="day.iso"
                        class="relative h-7 w-full min-w-0 rounded-full text-[13px] font-bold tabular-nums transition-colors"
                        :class="[
                          day.isSelected ? 'bg-slate-900 text-white' : 'text-slate-700 hover:bg-slate-100',
                          day.isToday && !day.isSelected ? 'ring-1 ring-slate-900' : ''
                        ]"
                        @click="selectCollapsedDay(day.iso)"
                      >
                        {{ day.day }}
                        <div
                          v-if="day.hasApps"
                          class="absolute left-1/2 -translate-x-1/2 bottom-0.5 flex items-center gap-0.5"
                        >
                          <span
                            v-for="(marker, idx) in day.markers"
                            :key="`${day.iso}-${marker.status}-${idx}`"
                            class="w-1 h-1 rounded-full"
                            :class="[day.isSelected ? 'ring-1 ring-white/40' : 'ring-1 ring-white']"
                            :style="{ backgroundColor: marker.color }"
                          ></span>
                        </div>
                      </button>
                    </div>
                  </div>

                  <button 
                    class="absolute top-1/2 -translate-y-1/2 -right-2 z-10 p-1.5 opacity-0 group-hover/nav:opacity-100 transition-all text-slate-400 hover:text-slate-900 hover:scale-110 active:scale-95 bg-white/80 backdrop-blur-sm rounded-full shadow-sm"
                    @click="navigateWeek(1)"
                  >
                    <ChevronRight class="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>

              <Calendar v-else v-model="selectedDate" class="rounded-2xl border-none p-0 mx-auto bg-transparent">
              <template #calendar-heading>
                <div class="h-1"></div>
              </template>
              <template #day-content="{ date }">
                <div v-if="hasAppointments(date)" class="absolute inset-0 pointer-events-none z-20 overflow-visible">
                  <div 
                    v-for="(appointment, idx) in getAppointmentsForDate(date).slice(0, 8)" 
                    :key="idx"
                    class="absolute top-1/2 left-1/2 w-1.5 h-1.5"
                    :style="{
                      transform: `translate(-50%, -50%) rotate(${(360 / Math.min(getAppointmentsForDate(date).length, 8)) * idx}deg) translateY(-11px)`
                    }"
                  >
                    <div
                      class="w-full h-full rounded-full shadow-sm border border-white/20"
                      :style="{ backgroundColor: getStatusDotColor(appointment.status) }"
                    ></div>
                  </div>
                </div>
              </template>
            </Calendar>
          </CardContent>

          <div class="sessions-shell min-h-0 flex flex-col border-t border-slate-200/40 bg-white/45">
            <CardHeader class="sessions-header flex flex-row items-center justify-between border-b px-3 py-2.5 gap-2 shrink-0">
              <div>
                <CardTitle class="text-[16px] font-black tracking-tight text-slate-900">Sessões</CardTitle>
                <CardDescription class="text-slate-500 mt-0.5 text-[10px] font-medium">{{ appointments.length }} em {{ selectedDateDescription }}</CardDescription>
              </div>
              <div class="sessions-icon h-7 w-7 rounded-[0.7rem] flex items-center justify-center text-white shadow-md shrink-0">
                <LayoutDashboard class="w-3.5 h-3.5" />
              </div>
            </CardHeader>
            <CardContent class="flex-1 min-h-0 p-0 overflow-y-auto custom-scrollbar">
              <div v-if="isLoading" class="flex justify-center py-8"><Spinner class="w-6 h-6 text-slate-400" /></div>
              <div v-else-if="appointments.length === 0" class="flex flex-col items-center justify-center h-full py-6 opacity-70 px-4 text-center">
                 <div class="w-10 h-10 bg-slate-100 rounded-full flex items-center justify-center mb-2 animate-pulse">
                   <Sparkles class="w-4 h-4 text-slate-400" />
                 </div>
                 <p class="text-slate-600 font-bold text-[12px]">Dia Livre</p>
                 <p class="text-slate-500 text-[10px]">Nenhum compromisso.</p>
              </div>
              <div v-else class="px-2 py-2">
                <div class="flex flex-col gap-2">
                  <Popover v-for="app in appointments" :key="app.id">
                    <PopoverTrigger asChild>
                      <div class="sessions-item p-2 rounded-[0.9rem] transition-all cursor-pointer duration-300 relative overflow-hidden group/card shadow-sm">
                        <div class="flex flex-col gap-1.5">
                          <div class="flex items-start justify-between gap-2">
                            <div class="flex items-center gap-2 min-w-0">
                              <div class="relative shrink-0">
                                <Avatar class="w-7 h-7 rounded-lg shadow-sm">
                                  <AvatarImage :src="resolveAvatarUrl(patientMap[app.patient_id])" />
                                  <AvatarFallback class="bg-slate-900 text-white font-bold text-[10px]">
                                    {{ avatarInitials(app.patient_name || patientMap[app.patient_id]?.name) }}
                                  </AvatarFallback>
                                </Avatar>
                                <span v-if="appointmentMode === 'hybrid'" class="absolute -top-1 -right-1 flex h-3.5 w-3.5 items-center justify-center rounded-full bg-white shadow-sm ring-1 ring-slate-100" :title="app.type">
                                  <component :is="getAppointmentTypeIcon(app.type)" class="w-2 h-2 text-slate-500" />
                                </span>
                              </div>
                              <div class="min-w-0">
                                <h4 class="text-[12px] font-black text-slate-900 tracking-tight truncate leading-tight">{{ app.patient_name || 'Paciente' }}</h4>
                                <div class="flex items-center gap-1.5 mt-0.5">
                                  <span class="text-[10px] font-bold text-slate-500">{{ formatTime(app.start_time) }}</span>
                                  <span :class="['px-1.5 py-0.5 rounded-full text-[7px] font-black uppercase tracking-widest', getStatusBadgeClass(app.status)]">
                                    {{ getStatusLabel(app.status) }}
                                  </span>
                                </div>
                              </div>
                            </div>
                            <div class="flex items-center gap-0 justify-end shrink-0">
                              <div v-if="updatingId === app.id" class="px-1">
                                <Spinner class="w-3 h-3 text-slate-400" />
                              </div>
                              <template v-else>
                                <ChevronRight class="w-3.5 h-3.5 text-slate-300 group-hover/card:text-slate-500 transition-colors" />
                              </template>
                            </div>
                          </div>
                          <p v-if="app.notes" class="text-[9px] text-slate-500 font-medium italic truncate px-0.5">{{ app.notes }}</p>
                        </div>
                      </div>
                    </PopoverTrigger>
                    <PopoverContent class="w-[280px] rounded-[1.5rem] border border-slate-100 bg-white p-0 shadow-2xl" side="left" :sideOffset="10">
                      <div class="border-b border-slate-50 px-4 py-3">
                        <p class="text-sm font-black text-slate-900 truncate">{{ app.patient_name || 'Paciente' }}</p>
                        <p class="text-[10px] font-bold uppercase tracking-widest text-slate-400 mt-1">
                          {{ formatTime(app.start_time) }} • {{ getStatusLabel(app.status) }}
                        </p>
                      </div>
                      <div class="p-3 space-y-2">
                        <div class="rounded-xl bg-slate-50 p-2.5">
                          <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-2">Confirmação</p>
                          <div class="flex flex-wrap gap-1.5">
                            <Button size="sm" variant="ghost" class="h-8 rounded-lg text-[10px] font-bold bg-white shadow-sm border border-slate-100 hover:bg-emerald-50 hover:text-emerald-600 transition-all px-2.5" @click="handleUpdateStatus(app.id, STATUS.CONFIRMED)">Confirmar</Button>
                            <Button size="sm" variant="ghost" class="h-8 rounded-lg text-[10px] font-bold bg-white shadow-sm border border-slate-100 hover:bg-emerald-50 hover:text-emerald-600 transition-all px-2.5" @click="handleUpdateStatus(app.id, STATUS.PAID)">Pagar</Button>
                            <Button size="sm" variant="ghost" class="h-8 rounded-lg text-[10px] font-bold bg-white shadow-sm border border-slate-100 hover:bg-amber-50 hover:text-amber-600 transition-all px-2.5" @click="handleUpdateStatus(app.id, STATUS.NOSHOW)">Faltou</Button>
                            <Button size="sm" variant="ghost" class="h-8 rounded-lg text-[10px] font-bold bg-white shadow-sm border border-slate-100 hover:bg-red-50 hover:text-red-500 transition-all px-2.5" @click="handleUpdateStatus(app.id, STATUS.CANCELED)">Cancelar</Button>
                          </div>
                        </div>
                        <div class="rounded-xl bg-slate-50 p-2.5">
                          <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-2">Assistente IA</p>
                          <div class="flex flex-col gap-1.5">
                            <Button variant="ghost" class="h-9 rounded-lg text-[11px] font-bold bg-white shadow-sm border border-slate-100 justify-start hover:bg-slate-50 transition-all px-3" @click="sendAiNegotiation(app)">
                              <Sparkles class="w-3.5 h-3.5 mr-2 text-amber-500" />
                              Negociar novo horário
                            </Button>
                            <Button variant="ghost" class="h-9 rounded-lg text-[11px] font-bold bg-white shadow-sm border border-slate-100 justify-start hover:bg-slate-50 transition-all px-3" @click="sendAiCancelOnly(app)">
                              <XCircle class="w-3.5 h-3.5 mr-2 text-red-400" />
                              Cancelar agora, remarcar depois
                            </Button>
                          </div>
                        </div>
                        <Button variant="neu" class="h-10 rounded-xl w-full text-[11px] font-black bg-slate-900 text-white shadow-lg shadow-slate-200/50 hover:bg-slate-800 transition-all" @click="openPreConsultation(app)">
                          Abrir prontuário
                        </Button>
                      </div>
                    </PopoverContent>
                  </Popover>
                </div>
              </div>
            </CardContent>
          </div>
        </Card>
      </aside>

      <section class="lg:order-1 min-w-0 animate-fade-in-up delay-75">
        <TimelineWidget :selectedDate="selectedDate" />
      </section>
    </div>

    <!-- Magnetic Tooltip Portal -->
    <Teleport to="body">
      <Transition name="tooltip">
        <div 
          v-if="tooltipVisible"
          class="fixed z-[9999] pointer-events-none bg-slate-900 text-white px-3 py-1.5 rounded-xl text-[11px] font-black uppercase tracking-widest shadow-2xl transition-transform duration-150 ease-out will-change-transform"
          :style="{ 
            left: '0px', 
            top: '0px', 
            transform: `translate3d(${tooltipX}px, ${tooltipY}px, 0)` 
          }"
        >
          {{ tooltipText }}
          <div class="absolute -top-1 left-4 w-2 h-2 bg-slate-900 rotate-45"></div>
        </div>
      </Transition>
    </Teleport>

  </main>
</template>

<style scoped>
:deep([data-slot="calendar-cell-trigger"]) {
  width: 2.3rem !important;
  height: 2.3rem !important;
  font-size: 0.86rem;
  position: relative;
  z-index: 10;
}

:deep([data-slot="calendar-cell-trigger"][data-today]:not([data-selected])) {
  background: transparent !important;
  color: #1f2937 !important;
  border-radius: 9999px !important;
  box-shadow: inset 0 0 0 1.5px rgba(30, 41, 59, 0.85);
}

:deep([data-slot="calendar-cell-trigger"][data-selected]) {
  border-radius: 9999px !important;
  background: #0f172a !important;
  color: #fff !important;
}

:deep([data-slot="calendar-cell"]) {
  padding: 1px !important;
}

.pb-safe { padding-bottom: max(0.75rem, env(safe-area-inset-bottom)); }

.tooltip-enter-active,
.tooltip-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.tooltip-enter-from,
.tooltip-leave-to {
  opacity: 0;
  transform: translate3d(var(--tw-translate-x), calc(var(--tw-translate-y) - 4px), 0) !important;
}

.sessions-header {
  border-color: #e2e8f0;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.92) 0%, rgba(248, 250, 252, 0.82) 100%);
}

.sessions-icon {
  background: linear-gradient(145deg, #334155 0%, #0f172a 100%);
}

.sessions-item {
  background: linear-gradient(140deg, #ffffff 0%, #f8fafc 100%);
  border: 1px solid #e2e8f0;
  box-shadow: 0 10px 22px -18px rgba(15, 23, 42, 0.3);
}

.sessions-item:hover {
  box-shadow: 0 18px 32px -22px rgba(15, 23, 42, 0.28);
}

.agenda-sidebar {
  min-width: 0;
}

.calendar-sidebar-card {
  width: 100%;
  box-shadow: 0 24px 58px -44px rgba(15, 23, 42, 0.24);
}

.sessions-shell {
  backdrop-filter: blur(4px);
}

.agenda-layout {
  align-items: start;
}
</style>
