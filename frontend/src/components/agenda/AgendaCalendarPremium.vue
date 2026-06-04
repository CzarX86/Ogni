<script setup lang="ts">
import { ref, computed, onMounted, watch, onBeforeUnmount } from 'vue'
import FullCalendar from '@fullcalendar/vue3'
import dayGridPlugin from '@fullcalendar/daygrid'
import timeGridPlugin from '@fullcalendar/timegrid'
import interactionPlugin from '@fullcalendar/interaction'
import ptBrLocale from '@fullcalendar/core/locales/pt-br'
import { useAppointments, type Appointment, appointmentsVersion } from '@/composables/useAppointments'
import { api } from '@/services/api'
import AppointmentForm from './AppointmentForm.vue'
import BillingSummary from '@/components/finance/BillingSummary.vue'
import AppointmentDetailModal from '@/components/agenda/AppointmentDetailModal.vue'
import { Spinner } from '@/components/ui/spinner'
import { Calendar, ChevronLeft, ChevronRight, Menu, Zap, Sparkles, Filter, Undo, Redo } from 'lucide-vue-next'

const { appointments, isLoading, fetchAppointments, createSlot, schedulePatient, updateStatus } = useAppointments()

const calendarRef = ref<InstanceType<typeof FullCalendar> | null>(null)
const showForm = ref(false)
const selectedAppointment = ref<any>(null)
const selectedDateTime = ref<string | null>(null)
const selectedDetailAppointmentId = ref<string | null>(null)
const showDetailModal = ref(false)
const loading = ref(false)
const patients = ref<any[]>([])

// Undo / Redo Stacks
const undoStack = ref<any[]>([])
const redoStack = ref<any[]>([])

// Swap or Cancel Modal states
const showSwapModal = ref(false)
const swapInfo = ref<any>({
  appointmentId: '',
  targetStart: '',
  targetEnd: '',
  oldStart: '',
  oldEnd: '',
  occupiedAppointmentId: '',
  occupiedPatientName: '',
  formattedDateTime: ''
})

// Reallocation mode banner state
const reallocatingAppointment = ref<any>(null)

// Registrar Keyboard shortcuts
onMounted(() => {
  window.addEventListener('keydown', handleGlobalKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', handleGlobalKeydown)
})

function handleGlobalKeydown(e: KeyboardEvent) {
  const isCmdOrCtrl = e.metaKey || e.ctrlKey
  if (isCmdOrCtrl && e.key.toLowerCase() === 'z') {
    e.preventDefault()
    if (e.shiftKey) {
      redo()
    } else {
      undo()
    }
  } else if (isCmdOrCtrl && e.key.toLowerCase() === 'y') {
    e.preventDefault()
    redo()
  }
}

async function undo() {
  if (undoStack.value.length === 0) return
  const action = undoStack.value.pop()
  try {
    loading.value = true
    if (action.type === 'move') {
      await api.put(`/appointments/${action.appointmentId}`, {
        start_time: action.oldStart,
        end_time: action.oldEnd
      })
      redoStack.value.push({
        type: 'move',
        appointmentId: action.appointmentId,
        oldStart: action.newStart,
        oldEnd: action.newEnd,
        newStart: action.oldStart,
        newEnd: action.oldEnd
      })
    } else if (action.type === 'swap_cancel') {
      await api.put(`/appointments/${action.movedAppointmentId}`, {
        start_time: action.oldMovedStart,
        end_time: action.oldMovedEnd
      })
      await api.patch(`/appointments/${action.cancelledAppointmentId}/status`, {
        status: 'agendado'
      })
      redoStack.value.push({
        type: 'swap_cancel',
        movedAppointmentId: action.movedAppointmentId,
        oldMovedStart: action.newMovedStart,
        oldMovedEnd: action.newMovedEnd,
        newMovedStart: action.oldMovedStart,
        newMovedEnd: action.oldMovedEnd,
        cancelledAppointmentId: action.cancelledAppointmentId
      })
    }
    refreshCalendar()
  } catch (err) {
    console.error('Failed to undo', err)
  } finally {
    loading.value = false
  }
}

async function redo() {
  if (redoStack.value.length === 0) return
  const action = redoStack.value.pop()
  try {
    loading.value = true
    if (action.type === 'move') {
      await api.put(`/appointments/${action.appointmentId}`, {
        start_time: action.newStart,
        end_time: action.newEnd
      })
      undoStack.value.push({
        type: 'move',
        appointmentId: action.appointmentId,
        oldStart: action.oldStart,
        oldEnd: action.oldEnd,
        newStart: action.newStart,
        newEnd: action.newEnd
      })
    } else if (action.type === 'swap_cancel') {
      await api.put(`/appointments/${action.movedAppointmentId}`, {
        start_time: action.newMovedStart,
        end_time: action.newMovedEnd
      })
      await api.patch(`/appointments/${action.cancelledAppointmentId}/status`, {
        status: 'cancelado'
      })
      undoStack.value.push({
        type: 'swap_cancel',
        movedAppointmentId: action.movedAppointmentId,
        oldMovedStart: action.oldMovedStart,
        oldMovedEnd: action.oldMovedEnd,
        newMovedStart: action.newMovedStart,
        newMovedEnd: action.newMovedEnd,
        cancelledAppointmentId: action.cancelledAppointmentId
      })
    }
    refreshCalendar()
  } catch (err) {
    console.error('Failed to redo', err)
  } finally {
    loading.value = false
  }
}

// Drag & Drop event drop handler
async function handleEventDrop(info: any) {
  const event = info.event
  const oldEvent = info.oldEvent
  const newStart = event.start.toISOString()
  const newEnd = event.end ? event.end.toISOString() : new Date(event.start.getTime() + 50 * 60000).toISOString()
  const oldStart = oldEvent.start.toISOString()
  const oldEnd = oldEvent.end ? oldEvent.end.toISOString() : new Date(oldEvent.start.getTime() + 50 * 60000).toISOString()
  
  const overlappingEvent = appointments.value.find(apt => {
    if (apt.id === event.id || !apt.patient_id || apt.status === 'cancelado') return false
    const aptStart = new Date(apt.start_time).getTime()
    const targetStart = new Date(newStart).getTime()
    return aptStart === targetStart
  })
  
  if (overlappingEvent) {
    info.revert()
    
    const formatted = new Date(newStart).toLocaleString('pt-BR', {
      weekday: 'long',
      hour: '2-digit',
      minute: '2-digit'
    })
    
    swapInfo.value = {
      appointmentId: event.id,
      targetStart: newStart,
      targetEnd: newEnd,
      oldStart: oldStart,
      oldEnd: oldEnd,
      occupiedAppointmentId: overlappingEvent.id,
      occupiedPatientName: overlappingEvent.patient?.name || 'Paciente',
      formattedDateTime: formatted
    }
    showSwapModal.value = true
  } else {
    try {
      loading.value = true
      await api.put(`/appointments/${event.id}`, {
        start_time: newStart,
        end_time: newEnd
      })
      redoStack.value = []
      undoStack.value.push({
        type: 'move',
        appointmentId: event.id,
        oldStart,
        oldEnd,
        newStart,
        newEnd
      })
      refreshCalendar()
    } catch (err) {
      info.revert()
      console.error('Failed to move appointment', err)
    } finally {
      loading.value = false
    }
  }
}

async function resolveSwap(decision: 'remanejar' | 'cancelar' | 'manter') {
  showSwapModal.value = false
  const info = swapInfo.value
  
  try {
    loading.value = true
    
    if (decision === 'cancelar') {
      await api.put(`/appointments/${info.appointmentId}`, {
        start_time: info.targetStart,
        end_time: info.targetEnd
      })
      await api.patch(`/appointments/${info.occupiedAppointmentId}/status`, {
        status: 'cancelado'
      })
      
      redoStack.value = []
      undoStack.value.push({
        type: 'swap_cancel',
        movedAppointmentId: info.appointmentId,
        oldMovedStart: info.oldStart,
        oldMovedEnd: info.oldEnd,
        newMovedStart: info.targetStart,
        newMovedEnd: info.targetEnd,
        cancelledAppointmentId: info.occupiedAppointmentId
      })
    } 
    else if (decision === 'remanejar') {
      await api.put(`/appointments/${info.appointmentId}`, {
        start_time: info.targetStart,
        end_time: info.targetEnd
      })
      reallocatingAppointment.value = appointments.value.find(apt => apt.id === info.occupiedAppointmentId)
    }
    else if (decision === 'manter') {
      await api.put(`/appointments/${info.appointmentId}`, {
        start_time: info.targetStart,
        end_time: info.targetEnd
      })
      redoStack.value = []
      undoStack.value.push({
        type: 'move',
        appointmentId: info.appointmentId,
        oldStart: info.oldStart,
        oldEnd: info.oldEnd,
        newStart: info.targetStart,
        newEnd: info.targetEnd
      })
    }
    
    refreshCalendar()
  } catch (err) {
    console.error('Failed to resolve swap', err)
  } finally {
    loading.value = false
  }
}

function cancelSwap() {
  showSwapModal.value = false
}

// Custom header states synced from FullCalendar instance
const currentTitle = ref('')
const currentView = ref('timeGridWeek')
const selectedDate = ref(new Date())

// Navigation popover states for the custom premium DatePicker
const showMiniCalendar = ref(false)
const miniCalMonth = ref(new Date())

const miniCalTitle = computed(() => {
  return miniCalMonth.value.toLocaleString('pt-BR', { month: 'long', year: 'numeric' })
})

function miniCalPrevMonth() {
  const d = new Date(miniCalMonth.value)
  d.setMonth(d.getMonth() - 1)
  miniCalMonth.value = d
}

function miniCalNextMonth() {
  const d = new Date(miniCalMonth.value)
  d.setMonth(d.getMonth() + 1)
  miniCalMonth.value = d
}

const miniCalDays = computed(() => {
  const year = miniCalMonth.value.getFullYear()
  const month = miniCalMonth.value.getMonth()
  
  // First day of the month
  const firstDayOfMonth = new Date(year, month, 1)
  // Day of week of the first day (0 = Sun, 6 = Sat)
  const startDayOffset = firstDayOfMonth.getDay()
  
  // Sunday of the grid start
  const startDate = new Date(firstDayOfMonth)
  startDate.setDate(1 - startDayOffset)
  
  return Array.from({ length: 42 }).map((_, idx) => {
    const day = new Date(startDate)
    day.setDate(startDate.getDate() + idx)
    
    const dateStr = day.toISOString().split('T')[0]
    
    // Check if there are appointments on this day
    const hasSlots = appointments.value.some(apt => {
      return apt.start_time.startsWith(dateStr) && !apt.patient_id && apt.status !== 'cancelado'
    })
    const hasBookings = appointments.value.some(apt => {
      return apt.start_time.startsWith(dateStr) && apt.patient_id && apt.status !== 'cancelado'
    })

    return {
      date: day,
      dayNumber: day.getDate(),
      dateStr,
      isCurrentMonth: day.getMonth() === month,
      isToday: new Date().toDateString() === day.toDateString(),
      isSelected: selectedDate.value.toDateString() === day.toDateString(),
      hasSlots,
      hasBookings
    }
  })
})

function selectDatePickerDay(dateStr: string) {
  const calendarApi = calendarRef.value?.getApi()
  if (calendarApi) {
    calendarApi.gotoDate(dateStr)
    selectedDate.value = calendarApi.getDate()
  }
  showMiniCalendar.value = false
}

// Navigation popover binding
const datePickerInput = ref<string>('')

const showBilling = ref(false)
const billingChargeAmount = ref(0)
const billingNote = ref('')
const billingPatientName = ref('')
const billingAppointmentDate = ref('')
const billingFinancialRecordId = ref('')

onMounted(async () => {
  try {
    patients.value = await api.get('/patients/')
  } catch (e) {
    console.error('Failed to fetch patients', e)
  }
})

// Custom events mapper using our premium palette
const calendarEvents = computed(() => {
  return appointments.value.map((apt: Appointment) => {
    const isSlot = !apt.patient_id
    
    // Custom colors matching our Soft Modern theme (avoid generic red/blue/green)
    let bgColor = '#D1D5DB' // slot-available
    let borderColor = '#9CA3AF'
    let textColor = '#1E293B'
    let glowClass = ''

    if (!isSlot) {
      if (apt.status === 'cancelado') {
        bgColor = '#FEE2E2' // Warm red pastel
        borderColor = '#FCA5A5'
        textColor = '#991B1B'
      } else if (apt.status === 'realizado') {
        bgColor = '#ECFDF5' // Emerald green pastel
        borderColor = '#A7F3D0'
        textColor = '#065F46'
      } else {
        // Agendado - warm slate/indigo-ish hybrid
        bgColor = '#E0F2FE' // Sky blue pastel
        borderColor = '#BAE6FD'
        textColor = '#0369A1'
        glowClass = 'shadow-sm border-l-4 border-sky-500'
      }
    }

    return {
      id: apt.id,
      title: isSlot ? 'Vaga disponível' : (apt.patient?.name || 'Paciente'),
      start: apt.start_time,
      end: apt.end_time,
      backgroundColor: bgColor,
      borderColor: borderColor,
      textColor: textColor,
      classNames: [
        'premium-calendar-event', 
        isSlot ? 'slot-available' : 'appointment-scheduled',
        glowClass
      ],
      extendedProps: {
        isSlot,
        status: apt.status,
        patient: apt.patient,
      }
    }
  })
})

// Calculate the 7 days of the current week (Sun-Sat) for our mobile week strip
const weekDays = computed(() => {
  const current = new Date(selectedDate.value)
  const sun = new Date(current.setDate(current.getDate() - current.getDay()))
  
  return Array.from({ length: 7 }).map((_, idx) => {
    const day = new Date(sun)
    day.setDate(sun.getDate() + idx)
    
    const dateStr = day.toISOString().split('T')[0]
    
    // Check if there are appointments on this day
    const hasAppointments = appointments.value.some(apt => {
      return apt.start_time.startsWith(dateStr) && apt.patient_id
    })

    return {
      date: day,
      dayNumber: day.getDate(),
      dayName: ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'][idx],
      dateStr,
      hasAppointments,
      isToday: new Date().toDateString() === day.toDateString(),
      isSelected: selectedDate.value.toDateString() === day.toDateString()
    }
  })
})

async function handleDateClick(info: any) {
  if (info.view.type === 'dayGridMonth') {
    changeView('timeGridDay', info.dateStr)
    return
  }
  
  if (reallocatingAppointment.value) {
    const targetStart = info.dateStr
    const duration = reallocatingAppointment.value.duration_minutes || 50
    const targetEnd = new Date(new Date(targetStart).getTime() + duration * 60000).toISOString()
    
    try {
      loading.value = true
      await api.put(`/appointments/${reallocatingAppointment.value.id}`, {
        start_time: targetStart,
        end_time: targetEnd
      })
      reallocatingAppointment.value = null
      refreshCalendar()
    } catch (err) {
      console.error('Failed to reallocate appointment', err)
    } finally {
      loading.value = false
    }
    return
  }
  
  selectedAppointment.value = null
  selectedDateTime.value = info.dateStr
  showForm.value = true
}

function handleEventClick(info: any) {
  const extendedProps = info.event.extendedProps
  if (extendedProps.status === 'cancelado') return

  selectedDetailAppointmentId.value = info.event.id
  showDetailModal.value = true
}

function refreshCalendar() {
  const calendarApi = calendarRef.value?.getApi()
  if (calendarApi) calendarApi.refetchEvents()
}

async function handleStatusChange(newStatus: string) {
  if (!selectedDetailAppointmentId.value) return
  try {
    loading.value = true
    const result = await updateStatus(selectedDetailAppointmentId.value, newStatus)

    if (newStatus === 'realizado' && result?.billing_info) {
      const event = calendarEvents.value.find(e => e.id === selectedDetailAppointmentId.value)
      billingChargeAmount.value = result.billing_info.charge_amount || 0
      billingNote.value = result.billing_info.note || ''
      billingPatientName.value = event?.extendedProps?.patient?.name || event?.title || 'Paciente'
      billingAppointmentDate.value = event?.start || ''
      billingFinancialRecordId.value = result.billing_info.financial_record_id || ''
      showBilling.value = true
    }
    refreshCalendar()
  } catch (e) {
    console.error('Failed to update status', e)
  } finally {
    loading.value = false
  }
}

const currentRange = ref<{ start: string; end: string } | null>(null)

function handleDatesSet(info: any) {
  currentRange.value = { start: info.start.toISOString(), end: info.end.toISOString() }
  fetchAppointments(info.start.toISOString(), info.end.toISOString())
  currentTitle.value = info.view.title
  currentView.value = info.view.type
  
  // Sync selectedDate with current visible calendar focus
  const calendarApi = calendarRef.value?.getApi()
  if (calendarApi) {
    selectedDate.value = calendarApi.getDate()
    datePickerInput.value = selectedDate.value.toISOString().split('T')[0]
    // Sync custom datepicker viewed month
    miniCalMonth.value = new Date(selectedDate.value)
  }
}

async function handleSave(data: any) {
  showForm.value = false
  try {
    loading.value = true
    if (data.action === 'create') {
      await createSlot(data.start_time, data.end_time)
    } else if (data.action === 'schedule') {
      await schedulePatient(data.appointment_id, data.patient_id)
    }
    refreshCalendar()
  } catch (e) {
    console.error('Failed to save', e)
  } finally {
    loading.value = false
  }
}

// Navigation Wrapper Actions
function navToday() {
  const calendarApi = calendarRef.value?.getApi()
  if (calendarApi) {
    calendarApi.today()
    selectedDate.value = calendarApi.getDate()
  }
}

function navPrev() {
  const calendarApi = calendarRef.value?.getApi()
  if (calendarApi) {
    calendarApi.prev()
    selectedDate.value = calendarApi.getDate()
  }
}

function navNext() {
  const calendarApi = calendarRef.value?.getApi()
  if (calendarApi) {
    calendarApi.next()
    selectedDate.value = calendarApi.getDate()
  }
}

function changeView(viewType: string, dateToGo?: string) {
  const calendarApi = calendarRef.value?.getApi()
  if (calendarApi) {
    if (dateToGo) {
      calendarApi.gotoDate(dateToGo)
    }
    calendarApi.changeView(viewType)
    currentView.value = viewType
  }
}

function selectDayMobile(dayDateStr: string) {
  const calendarApi = calendarRef.value?.getApi()
  if (calendarApi) {
    calendarApi.gotoDate(dayDateStr)
    calendarApi.changeView('timeGridDay')
    selectedDate.value = calendarApi.getDate()
  }
}

// Handle date selection from input/popover
watch(datePickerInput, (newVal) => {
  if (newVal) {
    const calendarApi = calendarRef.value?.getApi()
    if (calendarApi) {
      calendarApi.gotoDate(newVal)
      selectedDate.value = calendarApi.getDate()
    }
  }
})

// Refetch when appointmentsVersion bumps (e.g. patient created with default_appointment)
watch(appointmentsVersion, () => {
  if (currentRange.value) {
    fetchAppointments(currentRange.value.start, currentRange.value.end)
  }
})

const calendarOptions = computed(() => ({
  plugins: [dayGridPlugin, timeGridPlugin, interactionPlugin],
  initialView: 'timeGridWeek',
  locale: ptBrLocale,
  headerToolbar: false, // Turn off default header completely!
  slotMinTime: '07:00:00',
  slotMaxTime: '21:00:00',
  slotDuration: '00:30:00',
  allDaySlot: false,
  businessHours: {
    daysOfWeek: [1, 2, 3, 4, 5],
    startTime: '08:00',
    endTime: '19:00',
  },
  events: calendarEvents.value,
  eventTimeFormat: {
    hour: '2-digit' as const,
    minute: '2-digit' as const,
    hour12: false,
  },
  slotLabelFormat: {
    hour: '2-digit' as const,
    minute: '2-digit' as const,
    hour12: false,
  },
  firstDay: 0,
  editable: true,
  eventDrop: handleEventDrop,
  dateClick: handleDateClick,
  eventClick: handleEventClick,
  datesSet: handleDatesSet,
  height: 'auto',
}))
</script>

<template>
  <div class="agenda-premium-container space-y-4">
    <!-- PREMIUM OUTLOOK HEADER BAR -->
    <header class="glass rounded-2xl border border-slate-200/50 p-3 md:p-4 flex flex-col md:flex-row items-center justify-between gap-3 shadow-sm bg-white/70">
      
      <!-- Left: Navigation controls -->
      <div class="flex items-center gap-3 w-full md:w-auto justify-between md:justify-start">
        <div class="flex items-center gap-1.5">
          <button 
            @click="navToday"
            class="neu-flat px-4 py-2 text-xs font-bold text-slate-800 bg-white border border-slate-200/40 rounded-full hover:scale-105 active:scale-95 transition-all duration-300"
          >
            Hoje
          </button>
          
          <button 
            @click="navPrev"
            class="p-2 rounded-full hover:bg-slate-100/80 active:scale-90 transition-all text-slate-600"
            aria-label="Anterior"
          >
            <ChevronLeft class="w-4 h-4" />
          </button>
          
          <button 
            @click="navNext"
            class="p-2 rounded-full hover:bg-slate-100/80 active:scale-90 transition-all text-slate-600"
            aria-label="Próximo"
          >
            <ChevronRight class="w-4 h-4" />
          </button>

          <div class="h-4 w-px bg-slate-200/60 mx-1"></div>

          <button 
            @click="undo"
            :disabled="undoStack.length === 0"
            class="p-2 rounded-full hover:bg-slate-100/80 active:scale-90 transition-all text-slate-600 disabled:opacity-30 disabled:pointer-events-none"
            aria-label="Desfazer (Cmd+Z)"
            title="Desfazer (Cmd+Z)"
          >
            <Undo class="w-4 h-4" />
          </button>

          <button 
            @click="redo"
            :disabled="redoStack.length === 0"
            class="p-2 rounded-full hover:bg-slate-100/80 active:scale-90 transition-all text-slate-600 disabled:opacity-30 disabled:pointer-events-none"
            aria-label="Refazer (Cmd+Shift+Z)"
            title="Refazer (Cmd+Shift+Z)"
          >
            <Redo class="w-4 h-4" />
          </button>
        </div>

        <!-- Date range title triggering the custom premium DatePicker Popover -->
        <div class="relative flex items-center">
          <button 
            @click="showMiniCalendar = !showMiniCalendar"
            class="text-base md:text-lg font-black text-slate-800 tracking-tight pl-1 select-none flex items-center gap-1 hover:text-slate-600 transition-colors cursor-pointer"
          >
            {{ currentTitle }}
            <span class="text-slate-400 text-xs">▼</span>
          </button>

          <!-- PREMIUM DATEPICKER POPOVER -->
          <div 
            v-if="showMiniCalendar" 
            class="absolute left-0 top-full mt-2 z-50 bg-white border border-slate-200/80 shadow-xl rounded-[1.5rem] p-4 w-72 flex flex-col gap-3"
          >
            <!-- Popover Month Navigator Header -->
            <div class="flex items-center justify-between">
              <span class="text-xs font-black text-slate-800 uppercase tracking-wider">
                {{ miniCalTitle }}
              </span>
              <div class="flex items-center gap-1">
                <button 
                  @click.stop="miniCalPrevMonth" 
                  class="p-1 rounded-full hover:bg-slate-100 text-slate-600 transition-all cursor-pointer"
                >
                  <ChevronLeft class="w-3.5 h-3.5" />
                </button>
                <button 
                  @click.stop="miniCalNextMonth" 
                  class="p-1 rounded-full hover:bg-slate-100 text-slate-600 transition-all cursor-pointer"
                >
                  <ChevronRight class="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            <!-- Popover Weekdays Grid -->
            <div class="grid grid-cols-7 gap-1 text-center">
              <span 
                v-for="d in ['D', 'S', 'T', 'Q', 'Q', 'S', 'S']" 
                :key="d"
                class="text-[9px] font-black text-slate-400 uppercase tracking-widest"
              >
                {{ d }}
              </span>
            </div>

            <!-- Popover 42-day calendar monthly grid -->
            <div class="grid grid-cols-7 gap-1">
              <button 
                v-for="day in miniCalDays" 
                :key="day.dateStr"
                @click.stop="selectDatePickerDay(day.dateStr)"
                :class="[
                  'h-8 w-8 flex flex-col items-center justify-center rounded-lg text-xs font-bold transition-all relative cursor-pointer',
                  !day.isCurrentMonth ? 'text-slate-300 font-normal' : 'text-slate-700',
                  day.isSelected 
                    ? 'bg-slate-800 text-white shadow-md' 
                    : 'hover:bg-slate-100',
                  day.isToday && !day.isSelected ? 'border border-slate-300' : ''
                ]"
              >
                <span>{{ day.dayNumber }}</span>
                <!-- Indicators dots for slots (green) and bookings (blue) -->
                <div class="flex items-center gap-0.5 absolute bottom-0.5">
                  <span 
                    v-if="day.hasSlots" 
                    class="w-1 h-1 rounded-full bg-emerald-500" 
                    title="Vagas livres"
                  ></span>
                  <span 
                    v-if="day.hasBookings" 
                    class="w-1 h-1 rounded-full bg-sky-500" 
                    title="Horários ocupados"
                  ></span>
                </div>
              </button>
            </div>

            <!-- Popover Legend Indicators -->
            <div class="flex items-center justify-between border-t border-slate-100 pt-2 text-[9px] font-black uppercase tracking-widest text-slate-400 select-none">
              <div class="flex items-center gap-1">
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>
                <span>Vaga Livre</span>
              </div>
              <div class="flex items-center gap-1">
                <span class="w-1.5 h-1.5 rounded-full bg-sky-500"></span>
                <span>Ocupado</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Right: Segmented view control (Desktop) -->
      <div class="hidden md:flex items-center bg-slate-100 p-1 rounded-full border border-slate-200/30">
        <button 
          @click="changeView('timeGridDay')"
          :class="[
            'px-4 py-1.5 text-xs font-bold rounded-full transition-all duration-300',
            currentView === 'timeGridDay' 
              ? 'bg-white text-slate-800 shadow-sm' 
              : 'text-slate-500 hover:text-slate-800'
          ]"
        >
          Dia
        </button>
        
        <button 
          @click="changeView('timeGridWeek')"
          :class="[
            'px-4 py-1.5 text-xs font-bold rounded-full transition-all duration-300',
            currentView === 'timeGridWeek' 
              ? 'bg-white text-slate-800 shadow-sm' 
              : 'text-slate-500 hover:text-slate-800'
          ]"
        >
          Semana
        </button>
        
        <button 
          @click="changeView('dayGridMonth')"
          :class="[
            'px-4 py-1.5 text-xs font-bold rounded-full transition-all duration-300',
            currentView === 'dayGridMonth' 
              ? 'bg-white text-slate-800 shadow-sm' 
              : 'text-slate-500 hover:text-slate-800'
          ]"
        >
          Mês
        </button>
      </div>

      <!-- Right: Mobile View selector dropdown -->
      <div class="md:hidden w-full flex items-center justify-between gap-2 border-t border-slate-100 pt-2">
        <div class="flex bg-slate-100 p-0.5 rounded-full w-full justify-between">
          <button 
            @click="changeView('timeGridDay')"
            class="flex-1 text-center py-1.5 text-[11px] font-bold rounded-full transition-all"
            :class="currentView === 'timeGridDay' ? 'bg-white text-slate-800 shadow-sm' : 'text-slate-500'"
          >
            Dia
          </button>
          <button 
            @click="changeView('timeGridWeek')"
            class="flex-1 text-center py-1.5 text-[11px] font-bold rounded-full transition-all"
            :class="currentView === 'timeGridWeek' ? 'bg-white text-slate-800 shadow-sm' : 'text-slate-500'"
          >
            Semana
          </button>
          <button 
            @click="changeView('dayGridMonth')"
            class="flex-1 text-center py-1.5 text-[11px] font-bold rounded-full transition-all"
            :class="currentView === 'dayGridMonth' ? 'bg-white text-slate-800 shadow-sm' : 'text-slate-500'"
          >
            Mês
          </button>
        </div>
      </div>
    </header>

    <!-- MOBILE HORIZONTAL WEEK STRIP (Outlook Style) -->
    <div class="md:hidden block glass bg-white/70 border border-slate-200/50 rounded-2xl p-2.5 shadow-sm">
      <div class="grid grid-cols-7 gap-1">
        <button 
          v-for="day in weekDays" 
          :key="day.dateStr"
          @click="selectDayMobile(day.dateStr)"
          :class="[
            'flex flex-col items-center p-2 rounded-xl transition-all duration-300 cursor-pointer relative',
            day.isSelected 
              ? 'bg-slate-800 text-white shadow-md scale-105' 
              : 'hover:bg-slate-100 text-slate-600',
            day.isToday && !day.isSelected ? 'border border-slate-400' : ''
          ]"
        >
          <span class="text-[10px] uppercase font-black tracking-widest opacity-80 mb-1">
            {{ day.dayName }}
          </span>
          <span class="text-sm font-bold">
            {{ day.dayNumber }}
          </span>
          <!-- Dot indicating appointments -->
          <span 
            v-if="day.hasAppointments" 
            :class="[
              'absolute bottom-1 w-1 h-1 rounded-full',
              day.isSelected ? 'bg-white' : 'bg-sky-500'
            ]"
          ></span>
        </button>
      </div>
    </div>

    <!-- BANNER DE MODO DE REALOCAÇÃO ATIVA -->
    <div v-if="reallocatingAppointment" class="bg-amber-500/10 border border-amber-500/30 text-amber-800 rounded-2xl p-4 flex items-center justify-between gap-3 shadow-xs animate-fade-in">
      <div class="flex items-center gap-3">
        <Sparkles class="w-5 h-5 text-amber-600 animate-pulse" />
        <div>
          <p class="text-xs font-black">Modo de Realocação Ativa</p>
          <p class="text-[11px] opacity-90">Selecione e clique em qualquer horário vago no calendário para posicionar a consulta substituída de <strong>{{ reallocatingAppointment.patient?.name || 'Paciente' }}</strong>.</p>
        </div>
      </div>
      <button 
        @click="reallocatingAppointment = null"
        class="px-3 py-1.5 text-[10px] font-black text-amber-700 bg-amber-500/20 hover:bg-amber-500/30 rounded-lg transition-all"
      >
        Cancelar
      </button>
    </div>

    <!-- CALENDAR GRID AREA -->
    <div class="agenda-calendar-wrapper relative min-h-[400px]">
      <div v-if="isLoading" class="absolute inset-0 z-10 bg-white/60 flex items-center justify-center backdrop-blur-xs transition-opacity duration-300 rounded-3xl">
        <div class="flex flex-col items-center gap-2">
          <Spinner />
          <span class="text-xs text-slate-500 font-semibold">Carregando compromissos...</span>
        </div>
      </div>

      <div class="premium-fullcalendar-container">
        <FullCalendar
          ref="calendarRef"
          :options="calendarOptions"
        />
      </div>
    </div>

    <!-- Live overlay Modals and Forms -->
    <AppointmentForm
      v-if="showForm"
      :appointment="selectedAppointment"
      :appointment-date-time="selectedDateTime"
      :patients="patients"
      @save="handleSave"
      @close="showForm = false"
    />

    <BillingSummary
      v-if="showBilling"
      :patient-name="billingPatientName"
      :appointment-date="billingAppointmentDate"
      :charge-amount="billingChargeAmount"
      :billing-note="billingNote"
      :financial-record-id="billingFinancialRecordId"
      @close="showBilling = false"
    />

    <AppointmentDetailModal
      :open="showDetailModal"
      :appointment-id="selectedDetailAppointmentId"
      @close="showDetailModal = false"
      @updated="refreshCalendar"
      @deleted="refreshCalendar"
      @status-changed="handleStatusChange"
    />

    <!-- MODAL PREMIUM SWAP-OR-CANCEL CONTEXTUAL -->
    <div v-if="showSwapModal" class="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 backdrop-blur-xs animate-fade-in">
      <div class="bg-white rounded-[2rem] p-6 shadow-2xl max-w-md w-full border border-slate-100 animate-scale-in mx-4">
        <div class="flex items-center gap-3 mb-4">
          <div class="w-10 h-10 rounded-full bg-amber-500/10 flex items-center justify-center text-amber-600">
            <Sparkles class="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <h3 class="text-sm font-black text-slate-800">Conflito de Horário</h3>
            <p class="text-[10px] text-slate-400 uppercase font-bold tracking-wider">O slot de {{ swapInfo.formattedDateTime }} já está ocupado.</p>
          </div>
        </div>
        
        <p class="text-xs text-slate-600 mb-6 leading-relaxed">
          O horário selecionado está ocupado pela consulta de <strong>{{ swapInfo.occupiedPatientName }}</strong>. Como deseja gerenciar este conflito?
        </p>
        
        <div class="flex flex-col gap-2">
          <button 
            @click="resolveSwap('remanejar')"
            class="w-full py-3 px-4 text-xs font-bold text-slate-800 bg-slate-100 hover:bg-slate-200/80 rounded-xl transition-all flex items-center justify-center gap-2 cursor-pointer"
          >
            🔄 Remanejar {{ swapInfo.occupiedPatientName }} para outro slot
          </button>
          
          <button 
            @click="resolveSwap('cancelar')"
            class="w-full py-3 px-4 text-xs font-bold text-red-600 bg-red-50 hover:bg-red-100/60 rounded-xl transition-all flex items-center justify-center gap-2 cursor-pointer"
          >
            🚫 Cancelar a consulta de {{ swapInfo.occupiedPatientName }} esta semana
          </button>
          
          <button 
            @click="resolveSwap('manter')"
            class="w-full py-3 px-4 text-xs font-bold text-white bg-slate-900 hover:bg-slate-800 rounded-xl transition-all cursor-pointer"
          >
            ⚡ Forçar sobreposição (manter ambos no mesmo slot)
          </button>
          
          <button 
            @click="cancelSwap"
            class="w-full py-2.5 px-4 text-xs font-medium text-slate-400 hover:text-slate-600 bg-transparent rounded-xl transition-all cursor-pointer"
          >
            Voltar
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Premium FullCalendar Custom Theme Overrides matching 'Soft Modern' warm papers */
.premium-fullcalendar-container :deep(.fc) {
  font-family: inherit;
  --fc-border-color: rgba(226, 232, 240, 0.6);
  --fc-today-bg-color: rgba(253, 246, 227, 0.4);
  --fc-neutral-bg-color: #f8fafc;
  --fc-page-bg-color: #fdf6e3;
  border-radius: 1.5rem;
  overflow: hidden;
  background-color: #ffffff;
  padding: 8px;
}

.premium-fullcalendar-container :deep(.fc-col-header-cell) {
  padding: 10px 0;
  background-color: #f8fafc;
  font-weight: 800;
  color: #334155;
  font-size: 0.85rem;
  border-top-left-radius: 8px;
  border-top-right-radius: 8px;
}

.premium-fullcalendar-container :deep(.fc-timegrid-slot) {
  height: 48px !important;
  border-bottom: 1px dashed rgba(226, 232, 240, 0.4) !important;
}

.premium-fullcalendar-container :deep(.fc-event) {
  border-radius: 8px !important;
  padding: 2px 4px !important;
  font-size: 0.75rem !important;
  font-weight: 700 !important;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
  cursor: pointer !important;
  border-width: 1px !important;
}

.premium-fullcalendar-container :deep(.fc-event:hover) {
  transform: translateY(-1px) scale(1.02);
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03);
}

.premium-fullcalendar-container :deep(.fc-theme-standard) {
  border: 1px solid rgba(226, 232, 240, 0.8);
  border-radius: 1.5rem;
}

.premium-fullcalendar-container :deep(.fc-daygrid-day) {
  min-height: 100px;
}

.premium-fullcalendar-container :deep(.fc-daygrid-day-number) {
  font-weight: 700;
  color: #64748b;
  padding: 8px;
  font-size: 0.8rem;
}

/* Slot states styling */
.premium-fullcalendar-container :deep(.slot-available) {
  border-style: dashed !important;
  opacity: 0.85;
}

.premium-fullcalendar-container :deep(.slot-available:hover) {
  background-color: #f1f5f9 !important;
  opacity: 1;
}

.premium-fullcalendar-container :deep(.appointment-scheduled) {
  border-style: solid !important;
}

/* Remove default Fullcalendar ugly box shadow */
.premium-fullcalendar-container :deep(.fc-scroller) {
  scrollbar-width: thin;
  scrollbar-color: #cbd5e1 transparent;
}
</style>
