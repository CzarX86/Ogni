import { ref } from 'vue'
import { api } from '@/services/api'

export interface Appointment {
  id: string
  psychologist_id: string
  patient_id: string | null
  patient: { id: string; name: string } | null
  title: string | null
  start_time: string
  end_time: string
  status: 'agendado' | 'confirmado' | 'realizado' | 'cancelado'
  color: string | null
  notes: string | null
}

export function useAppointments() {
  const appointments = ref<Appointment[]>([])
  const isLoading = ref(false)
  const error = ref<string | null>(null)

  const fetchAppointments = async (start: string, end: string) => {
    isLoading.value = true
    error.value = null
    try {
      const data = await api.get(`/appointments?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`)
      appointments.value = data
    } catch (e: any) {
      error.value = e.message || 'Failed to load appointments'
    } finally {
      isLoading.value = false
    }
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

  const updateStatus = async (appointmentId: string, status: string) => {
    const result = await api.patch(`/appointments/${appointmentId}/status`, {
      status,
    })
    return result
  }

  return {
    appointments,
    isLoading,
    error,
    fetchAppointments,
    createSlot,
    schedulePatient,
    updateStatus,
  }
}
