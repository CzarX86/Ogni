import { ref } from 'vue'
import { api } from '@/services/api'

export interface Appointment {
  id: string
  psychologist_id: string
  patient_id: string | null
  patient: { id: string; name: string; phone?: string } | null
  start_time: string
  end_time: string
  status: 'agendado' | 'confirmado' | 'em_andamento' | 'concluido' | 'cancelado'
  type: string
  notes: string | null
  color: string | null
  clinical_note_id: string | null
  title?: string | null
}

export const STATUS_LABELS: Record<Appointment['status'], string> = {
  agendado: 'Agendada',
  confirmado: 'Confirmada',
  em_andamento: 'Em Andamento',
  concluido: 'Concluída',
  cancelado: 'Cancelada',
}

// Shared reactive refresh trigger across components
export const appointmentsVersion = ref(0)
export function triggerAppointmentsRefresh() {
  appointmentsVersion.value++
}

export function useAppointments() {
  const appointments = ref<Appointment[]>([])
  const isLoading = ref(false)
  const error = ref<string | null>(null)

  const fetchAppointments = async (start: string, end: string, status?: string) => {
    isLoading.value = true
    error.value = null
    try {
      const params = new URLSearchParams({ start, end })
      if (status) params.set('status', status)
      const data = await api.get(`/appointments?${params}`)
      appointments.value = data
    } catch (e: any) {
      error.value = e.message || 'Failed to load appointments'
    } finally {
      isLoading.value = false
    }
  }

  const getAppointment = async (id: string) => {
    return api.get(`/appointments/${id}`)
  }

  const createSlot = async (startTime: string, endTime: string) => {
    const result = await api.post('/appointments', {
      start_time: startTime,
      end_time: endTime,
    })
    return result
  }

  const schedulePatient = async (appointmentId: string, patientId: string) => {
    const result = await api.patch(`/appointments/${appointmentId}/schedule`, {
      patient_id: patientId,
    })
    return result
  }

  const updateAppointment = async (id: string, data: Partial<Pick<Appointment, 'start_time' | 'end_time' | 'patient_id' | 'type' | 'notes'>>) => {
    return api.put(`/appointments/${id}`, data)
  }

  const updateStatus = async (appointmentId: string, status: string) => {
    const result = await api.patch(`/appointments/${appointmentId}/status`, { status })
    return result
  }

  const deleteAppointment = async (id: string) => {
    return api.delete(`/appointments/${id}`)
  }

  return {
    appointments,
    isLoading,
    error,
    fetchAppointments,
    getAppointment,
    createSlot,
    schedulePatient,
    updateAppointment,
    updateStatus,
    deleteAppointment,
  }
}
