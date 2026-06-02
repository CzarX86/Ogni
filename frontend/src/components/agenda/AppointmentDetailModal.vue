<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Spinner } from '@/components/ui/spinner'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { toast } from '@/components/ui/sonner'
import { Calendar, Clock, MapPin, Monitor, User, FileText, Trash2, Edit3 } from 'lucide-vue-next'
import { useAppointments, STATUS_LABELS, type Appointment } from '@/composables/useAppointments'
import { resolveAvatarUrl, avatarInitials } from '@/lib/avatar'

const props = defineProps<{
  open: boolean
  appointmentId: string | null
}>()

const emit = defineEmits<{
  close: []
  updated: []
  deleted: []
}>()

const router = useRouter()
const { getAppointment, updateAppointment, updateStatus, deleteAppointment } = useAppointments()

const appointment = ref<Appointment | null>(null)
const isLoading = ref(false)
const isSaving = ref(false)
const isEditing = ref(false)

const editForm = ref({
  start_time: '',
  end_time: '',
  type: '',
  notes: '',
})

const statusBadgeClass = (status: string) => {
  const map: Record<string, string> = {
    agendado: 'bg-blue-100 text-blue-700',
    confirmado: 'bg-emerald-100 text-emerald-700',
    em_andamento: 'bg-amber-100 text-amber-700',
    concluido: 'bg-slate-200 text-slate-600',
    cancelado: 'bg-red-100 text-red-700',
  }
  return map[status] || 'bg-slate-100 text-slate-600'
}

const availableActions = computed(() => {
  if (!appointment.value) return []
  const s = appointment.value.status
  if (s === 'agendado') return [
    { label: 'Confirmar', status: 'confirmado', variant: 'default' as const },
  ]
  if (s === 'confirmado') return [
    { label: 'Iniciar Consulta', status: 'em_andamento', variant: 'default' as const },
  ]
  if (s === 'em_andamento') return [
    { label: 'Concluir', status: 'concluido', variant: 'default' as const },
  ]
  return []
})

const canEdit = computed(() => {
  if (!appointment.value) return false
  return ['agendado', 'confirmado'].includes(appointment.value.status)
})

const canCancel = computed(() => {
  if (!appointment.value) return false
  return ['agendado', 'confirmado', 'em_andamento'].includes(appointment.value.status)
})

const formatTime = (iso: string) => {
  try {
    return new Date(iso).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
  } catch {
    return iso
  }
}

const formatDate = (iso: string) => {
  try {
    return new Date(iso).toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' })
  } catch {
    return iso
  }
}

const loadAppointment = async () => {
  if (!props.appointmentId) return
  isLoading.value = true
  try {
    appointment.value = await getAppointment(props.appointmentId)
  } catch {
    toast.error('Erro ao carregar consulta')
  } finally {
    isLoading.value = false
  }
}

const handleStatusAction = async (status: string) => {
  if (!appointment.value) return
  try {
    await updateStatus(appointment.value.id, status)
    appointment.value.status = status as Appointment['status']
    emit('updated')
    toast.success(`Consulta ${STATUS_LABELS[status as keyof typeof STATUS_LABELS]}`)
  } catch {
    toast.error('Erro ao atualizar status')
  }
}

const handleCancel = async () => {
  if (!appointment.value || !confirm('Cancelar esta consulta?')) return
  try {
    await updateStatus(appointment.value.id, 'cancelado')
    appointment.value.status = 'cancelado'
    emit('updated')
    toast.success('Consulta cancelada')
  } catch {
    toast.error('Erro ao cancelar')
  }
}

const handleDelete = async () => {
  if (!appointment.value || !confirm('Remover permanentemente esta consulta?')) return
  try {
    await deleteAppointment(appointment.value.id)
    emit('deleted')
    emit('close')
    toast.success('Consulta removida')
  } catch {
    toast.error('Erro ao remover')
  }
}

const startEditing = () => {
  if (!appointment.value) return
  editForm.value = {
    start_time: appointment.value.start_time,
    end_time: appointment.value.end_time,
    type: appointment.value.type,
    notes: appointment.value.notes || '',
  }
  isEditing.value = true
}

const saveEdit = async () => {
  if (!appointment.value) return
  isSaving.value = true
  try {
    const updated = await updateAppointment(appointment.value.id, editForm.value)
    appointment.value = { ...appointment.value, ...updated }
    isEditing.value = false
    emit('updated')
    toast.success('Consulta atualizada')
  } catch (e: any) {
    if (e?.response?.status === 409) {
      toast.error('Horário conflitante com outra consulta')
    } else {
      toast.error('Erro ao atualizar')
    }
  } finally {
    isSaving.value = false
  }
}

const openPatientRecord = () => {
  if (!appointment.value?.patient_id) return
  router.push(`/pacientes/${appointment.value.patient_id}?tab=evolution`)
  emit('close')
}

watch(() => props.appointmentId, () => {
  if (props.appointmentId) loadAppointment()
}, { immediate: true })
</script>

<template>
  <Dialog :open="open" @update:open="(v) => { if (!v) emit('close') }">
    <DialogContent class="sm:max-w-[480px]">
      <DialogHeader>
        <DialogTitle v-if="appointment">
          {{ appointment.patient?.name || 'Slot disponível' }}
        </DialogTitle>
        <DialogDescription v-if="appointment">
          {{ formatDate(appointment.start_time) }}
        </DialogDescription>
      </DialogHeader>

      <div v-if="isLoading" class="flex justify-center py-8">
        <Spinner />
      </div>

      <template v-else-if="appointment">
        <!-- Patient Info -->
        <div v-if="appointment.patient" class="flex items-center gap-3 p-3 rounded-lg bg-slate-50">
          <Avatar>
            <AvatarImage :src="resolveAvatarUrl(appointment.patient_id!, 'patient')" />
            <AvatarFallback>{{ avatarInitials(appointment.patient.name) }}</AvatarFallback>
          </Avatar>
          <div class="flex-1 min-w-0">
            <p class="font-semibold text-slate-900 truncate">{{ appointment.patient.name }}</p>
            <button class="text-xs text-slate-500 hover:text-slate-700 underline" @click="openPatientRecord">
              Abrir prontuário
            </button>
          </div>
          <span :class="['px-2 py-1 rounded-full text-xs font-bold', statusBadgeClass(appointment.status)]">
            {{ STATUS_LABELS[appointment.status] }}
          </span>
        </div>

        <!-- Time & Type -->
        <div class="space-y-3">
          <template v-if="!isEditing">
            <div class="flex items-center gap-2 text-slate-600">
              <Clock class="w-4 h-4" />
              <span class="font-medium">{{ formatTime(appointment.start_time) }} — {{ formatTime(appointment.end_time) }}</span>
            </div>
            <div class="flex items-center gap-2 text-slate-600">
              <Monitor v-if="appointment.type === 'Online'" class="w-4 h-4" />
              <MapPin v-else class="w-4 h-4" />
              <span>{{ appointment.type || 'Presencial' }}</span>
            </div>
          </template>

          <!-- Edit Form -->
          <template v-else>
            <div class="space-y-3">
              <div class="grid grid-cols-2 gap-2">
                <div>
                  <Label>Início</Label>
                  <Input v-model="editForm.start_time" type="datetime-local" />
                </div>
                <div>
                  <Label>Fim</Label>
                  <Input v-model="editForm.end_time" type="datetime-local" />
                </div>
              </div>
              <div>
                <Label>Tipo</Label>
                <select v-model="editForm.type" class="w-full h-10 rounded-lg border border-slate-200 px-3 text-sm">
                  <option value="Presencial">Presencial</option>
                  <option value="Online">Online</option>
                </select>
              </div>
              <div>
                <Label>Notas</Label>
                <Input v-model="editForm.notes" placeholder="Notas da consulta..." />
              </div>
              <div class="flex gap-2">
                <Button size="sm" @click="saveEdit" :disabled="isSaving">
                  {{ isSaving ? 'Salvando...' : 'Salvar' }}
                </Button>
                <Button size="sm" variant="outline" @click="isEditing = false">Cancelar</Button>
              </div>
            </div>
          </template>

          <!-- Notes -->
          <div v-if="appointment.notes && !isEditing" class="flex items-start gap-2 text-slate-500 text-sm">
            <FileText class="w-4 h-4 mt-0.5 shrink-0" />
            <span>{{ appointment.notes }}</span>
          </div>

          <!-- Clinical Note Link -->
          <div v-if="appointment.clinical_note_id" class="flex items-center gap-2">
            <Button variant="outline" size="sm" @click="openPatientRecord">
              <FileText class="w-4 h-4 mr-1" />
              Ver nota clínica
            </Button>
          </div>
        </div>

        <!-- Actions -->
        <DialogFooter class="flex-col gap-2 sm:flex-col">
          <!-- Status actions -->
          <div v-if="availableActions.length" class="flex gap-2 w-full">
            <Button
              v-for="action in availableActions"
              :key="action.status"
              :variant="action.variant"
              class="flex-1"
              @click="handleStatusAction(action.status)"
            >
              {{ action.label }}
            </Button>
          </div>

          <!-- Secondary actions -->
          <div class="flex gap-2 w-full">
            <Button v-if="canEdit" variant="outline" size="sm" class="flex-1" @click="startEditing">
              <Edit3 class="w-3.5 h-3.5 mr-1" />
              Editar
            </Button>
            <Button v-if="canCancel" variant="outline" size="sm" class="flex-1 text-red-600 hover:text-red-700" @click="handleCancel">
              Cancelar
            </Button>
            <Button v-if="appointment.status === 'cancelado'" variant="outline" size="sm" class="flex-1 text-red-600" @click="handleDelete">
              <Trash2 class="w-3.5 h-3.5 mr-1" />
              Remover
            </Button>
          </div>
        </DialogFooter>
      </template>
    </DialogContent>
  </Dialog>
</template>
