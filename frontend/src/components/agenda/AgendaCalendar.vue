<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import FullCalendar from '@fullcalendar/vue3'
import dayGridPlugin from '@fullcalendar/daygrid'
import timeGridPlugin from '@fullcalendar/timegrid'
import interactionPlugin from '@fullcalendar/interaction'
import ptBrLocale from '@fullcalendar/core/locales/pt-br'
import { useAppointments, type Appointment } from '@/composables/useAppointments'
import { api } from '@/services/api'
import AppointmentForm from './AppointmentForm.vue'
import BillingSummary from '@/components/finance/BillingSummary.vue'
import { Spinner } from '@/components/ui/spinner'

const { appointments, isLoading, fetchAppointments, createSlot, schedulePatient, updateStatus } = useAppointments()

const calendarRef = ref<InstanceType<typeof FullCalendar> | null>(null)
const showForm = ref(false)
const selectedAppointment = ref<any>(null)
const selectedDateTime = ref<string | null>(null)
const showContextMenu = ref(false)
const contextMenuX = ref(0)
const contextMenuY = ref(0)
const activeEventId = ref<string | null>(null)
const loading = ref(false)
const patients = ref<any[]>([])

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

const fetchPatients = async () => {
  try {
    patients.value = await api.get('/patients/')
  } catch (e) {
    console.error('Failed to fetch patients', e)
  }
}

const calendarEvents = computed(() => {
  return appointments.value.map((apt: Appointment) => {
    const isSlot = !apt.patient_id
    return {
      id: apt.id,
      title: isSlot ? 'Vaga disponivel' : (apt.patient?.name || 'Paciente'),
      start: apt.start_time,
      end: apt.end_time,
      backgroundColor: isSlot ? '#d1d5db' : (apt.status === 'cancelado' ? '#fca5a5' : '#3b82f6'),
      borderColor: isSlot ? '#9ca3af' : (apt.status === 'cancelado' ? '#ef4444' : '#2563eb'),
      textColor: isSlot ? '#374151' : '#ffffff',
      classNames: isSlot ? ['slot-available'] : [],
      extendedProps: {
        isSlot,
        status: apt.status,
        patient: apt.patient,
      }
    }
  })
})

function handleDateClick(info: any) {
  // If month view, switch to day view for that date
  if (info.view.type === 'dayGridMonth') {
    const calendarApi = calendarRef.value?.getApi()
    if (calendarApi) {
      calendarApi.changeView('timeGridDay', info.dateStr)
    }
    return
  }

  // Time view: open AppointmentForm in create-slot mode
  selectedAppointment.value = null
  selectedDateTime.value = info.dateStr
  showForm.value = true
}

function handleEventClick(info: any) {
  const extendedProps = info.event.extendedProps

  // Cancelled appointments are terminal - no context menu
  if (extendedProps.status === 'cancelado') {
    return
  }

  // Show context menu
  activeEventId.value = info.event.id
  contextMenuX.value = info.jsEvent.clientX
  contextMenuY.value = info.jsEvent.clientY
  showContextMenu.value = true
}

function closeContextMenu() {
  showContextMenu.value = false
  activeEventId.value = null
}

async function handleStatusChange(newStatus: string) {
  showContextMenu.value = false
  if (!activeEventId.value) return

  try {
    loading.value = true
    const result = await updateStatus(activeEventId.value, newStatus)

    if (newStatus === 'realizado' && result?.billing_info) {
      const event = calendarEvents.value.find(e => e.id === activeEventId.value)
      billingChargeAmount.value = result.billing_info.charge_amount || 0
      billingNote.value = result.billing_info.note || ''
      billingPatientName.value = event?.extendedProps?.patient?.name || event?.title || 'Paciente'
      billingAppointmentDate.value = event?.start || ''
      billingFinancialRecordId.value = result.billing_info.financial_record_id || ''
      showBilling.value = true
    }

    const calendarApi = calendarRef.value?.getApi()
    if (calendarApi) {
      calendarApi.refetchEvents()
    }
  } catch (e) {
    console.error('Failed to update status', e)
  } finally {
    loading.value = false
    activeEventId.value = null
  }
}

function handleDatesSet(info: any) {
  fetchAppointments(info.start.toISOString(), info.end.toISOString())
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
    // Refresh calendar
    const calendarApi = calendarRef.value?.getApi()
    if (calendarApi) {
      calendarApi.refetchEvents()
    }
  } catch (e) {
    console.error('Failed to save', e)
  } finally {
    loading.value = false
  }
}

const currentStatus = computed(() => {
  if (!activeEventId.value) return null
  const apt = appointments.value.find((a: Appointment) => a.id === activeEventId.value)
  return apt?.status || null
})

const calendarOptions = computed(() => ({
  plugins: [dayGridPlugin, timeGridPlugin, interactionPlugin],
  initialView: 'timeGridWeek',
  locale: ptBrLocale,
  headerToolbar: {
    left: 'prev,next today',
    center: 'title',
    right: 'dayGridMonth,timeGridWeek,timeGridDay',
  },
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
  dateClick: handleDateClick,
  eventClick: handleEventClick,
  datesSet: handleDatesSet,
  height: 'auto',
}))
</script>

<template>
  <div class="agenda-calendar relative">
    <div v-if="loading" class="flex justify-center py-12">
      <Spinner />
    </div>

    <FullCalendar
      ref="calendarRef"
      :options="calendarOptions"
    />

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
      appointment-id=""
      @close="showBilling = false"
    />

    <!-- Status context menu (click on existing appointment) -->
    <div
      v-if="showContextMenu"
      class="fixed z-50 bg-white shadow-lg rounded-lg border p-2"
      :style="{ top: contextMenuY + 'px', left: contextMenuX + 'px' }"
      @click.stop
    >
      <template v-if="currentStatus === 'agendado'">
        <button
          @click="handleStatusChange('confirmado')"
          class="block w-full text-left px-3 py-1.5 hover:bg-gray-100 rounded text-sm"
        >
          Confirmar
        </button>
        <button
          @click="handleStatusChange('cancelado')"
          class="block w-full text-left px-3 py-1.5 hover:bg-gray-100 rounded text-sm text-red-600"
        >
          Cancelar
        </button>
      </template>
      <template v-else-if="currentStatus === 'confirmado'">
        <button
          @click="handleStatusChange('realizado')"
          class="block w-full text-left px-3 py-1.5 hover:bg-gray-100 rounded text-sm"
        >
          Marcar Presenca
        </button>
        <button
          @click="handleStatusChange('cancelado')"
          class="block w-full text-left px-3 py-1.5 hover:bg-gray-100 rounded text-sm text-red-600"
        >
          Cancelar
        </button>
      </template>
      <template v-else-if="currentStatus === 'realizado'">
        <div class="px-3 py-1.5 text-sm text-gray-400 italic">
          Ja finalizada
        </div>
      </template>
      <template v-else-if="currentStatus === 'cancelado'">
        <div class="px-3 py-1.5 text-sm text-gray-400 italic">
          Ja cancelada
        </div>
      </template>
    </div>

    <!-- Click overlay to close context menu -->
    <div
      v-if="showContextMenu"
      class="fixed inset-0 z-40"
      @click="closeContextMenu"
    />
  </div>
</template>

<style scoped>
.agenda-calendar :deep(.fc) {
  font-family: inherit;
}

.agenda-calendar :deep(.fc-toolbar-title) {
  font-size: 1.25rem;
  font-weight: 700;
}

.agenda-calendar :deep(.fc-button) {
  text-transform: capitalize;
}

.agenda-calendar :deep(.fc-button-primary) {
  background-color: #1e293b;
  border-color: #1e293b;
}

.agenda-calendar :deep(.fc-button-primary:not(:disabled).fc-button-active) {
  background-color: #334155;
  border-color: #334155;
}

.agenda-calendar :deep(.fc-button-primary:hover) {
  background-color: #334155;
  border-color: #334155;
}

.agenda-calendar :deep(.fc-day-today) {
  background-color: #f8fafc;
}
</style>
