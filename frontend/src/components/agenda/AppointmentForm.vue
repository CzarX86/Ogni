<script setup lang="ts">
import { ref, computed } from 'vue'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'

const props = defineProps<{
  appointment: any | null
  appointmentDateTime: string | null
  patients: any[]
}>()

const emit = defineEmits<{
  save: [data: any]
  close: []
}>()

const durationMinutes = ref('50')
const selectedPatientId = ref('')

const modalTitle = computed(() => {
  if (!props.appointment) return 'Criar horario'
  if (props.appointment && !props.appointment.patient_id) return 'Agendar paciente'
  return 'Detalhes da consulta'
})

function formatDateTime(iso: string | null): string {
  if (!iso) return ''
  const d = new Date(iso)
  return d.toLocaleString('pt-BR', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit', hour12: false,
  })
}

function statusLabel(status: string): string {
  const labels: Record<string, string> = {
    agendado: 'Agendado',
    confirmado: 'Confirmado',
    realizado: 'Realizado',
    cancelado: 'Cancelado',
  }
  return labels[status] || status
}

function handleCreateSlot() {
  if (!props.appointmentDateTime) return
  const startTime = new Date(props.appointmentDateTime)
  const endTime = new Date(startTime.getTime() + parseInt(durationMinutes.value) * 60000)
  emit('save', {
    action: 'create',
    start_time: startTime.toISOString(),
    end_time: endTime.toISOString(),
  })
}

function handleSchedule() {
  if (!selectedPatientId.value || !props.appointment) return
  emit('save', {
    action: 'schedule',
    appointment_id: props.appointment.id,
    patient_id: selectedPatientId.value,
  })
}
</script>

<template>
  <div class="fixed inset-0 bg-black/50 z-50 flex items-center justify-center" @click.self="$emit('close')">
    <div class="bg-white rounded-xl shadow-2xl p-6 w-full max-w-md mx-4">
      <h2 class="text-lg font-semibold mb-4">{{ modalTitle }}</h2>

      <!-- Mode: Create slot (no appointment selected) -->
      <template v-if="!appointment">
        <p class="text-sm text-gray-600 mb-4">
          Novo horario: {{ formatDateTime(appointmentDateTime) }}
        </p>
        <div class="space-y-2 mb-4">
          <Label>Duracao (min)</Label>
          <Select v-model="durationMinutes">
            <SelectTrigger>
              <SelectValue placeholder="50 min" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="30">30 min</SelectItem>
              <SelectItem value="50">50 min</SelectItem>
              <SelectItem value="60">60 min</SelectItem>
              <SelectItem value="90">90 min</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <div class="flex justify-end gap-2">
          <Button variant="outline" @click="$emit('close')">Cancelar</Button>
          <Button @click="handleCreateSlot">Criar Vaga</Button>
        </div>
      </template>

      <!-- Mode: Schedule patient into slot (patient_id=NULL) -->
      <template v-else-if="appointment && !appointment.patient_id">
        <div class="mb-4">
          <Label>Selecionar Paciente</Label>
          <Select v-model="selectedPatientId">
            <SelectTrigger>
              <SelectValue placeholder="Escolher paciente..." />
            </SelectTrigger>
            <SelectContent>
              <SelectItem v-for="p in patients" :key="p.id" :value="p.id">
                {{ p.name }}
              </SelectItem>
            </SelectContent>
          </Select>
        </div>
        <div class="flex justify-end gap-2">
          <Button variant="outline" @click="$emit('close')">Cancelar</Button>
          <Button :disabled="!selectedPatientId" @click="handleSchedule">
            Agendar
          </Button>
        </div>
      </template>

      <!-- Mode: View/edit existing appointment -->
      <template v-else>
        <div class="space-y-2 mb-4">
          <p><strong>Paciente:</strong> {{ appointment.patient?.name || 'N/A' }}</p>
          <p><strong>Horario:</strong> {{ formatDateTime(appointment.start_time) }}</p>
          <p><strong>Status:</strong> {{ statusLabel(appointment.status) }}</p>
        </div>
        <div class="flex justify-end gap-2">
          <Button variant="outline" @click="$emit('close')">Fechar</Button>
        </div>
      </template>
    </div>
  </div>
</template>
