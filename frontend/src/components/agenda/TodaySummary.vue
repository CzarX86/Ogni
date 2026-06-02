<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { api } from '@/services/api'
import { Card, CardContent } from '@/components/ui/card'
import { Spinner } from '@/components/ui/spinner'
import { Calendar, Clock, MapPin, Monitor, Users } from 'lucide-vue-next'
import { STATUS_LABELS } from '@/composables/useAppointments'

const emit = defineEmits<{
  goToToday: []
}>()

const todayAppointments = ref<any[]>([])
const isLoading = ref(false)

const todayStr = computed(() => {
  const d = new Date()
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
})

const total = computed(() => todayAppointments.value.length)

const activeAppointments = computed(() =>
  todayAppointments.value.filter((a: any) => a.status !== 'cancelado')
)

const nextAppointment = computed(() => {
  const now = new Date()
  const upcoming = activeAppointments.value
    .filter((a: any) => new Date(a.start_time) > now)
    .sort((a: any, b: any) => new Date(a.start_time).getTime() - new Date(b.start_time).getTime())
  return upcoming[0] || null
})

const statusCounts = computed(() => {
  const counts: Record<string, number> = { agendado: 0, confirmado: 0, em_andamento: 0, concluido: 0 }
  activeAppointments.value.forEach((a: any) => {
    const s = a.status
    if (s in counts) counts[s]++
  })
  return counts
})

const formatTime = (iso: string) => {
  try {
    return new Date(iso).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
  } catch {
    return ''
  }
}

const fetchToday = async () => {
  isLoading.value = true
  try {
    const start = `${todayStr.value}T00:00:00`
    const end = `${todayStr.value}T23:59:59`
    todayAppointments.value = await api.get(`/appointments?start=${start}&end=${end}`)
  } catch {
    // silent
  } finally {
    isLoading.value = false
  }
}

const statusBadgeClass = (status: string) => {
  const map: Record<string, string> = {
    agendado: 'bg-blue-100 text-blue-700',
    confirmado: 'bg-emerald-100 text-emerald-700',
    em_andamento: 'bg-amber-100 text-amber-700',
    concluido: 'bg-slate-200 text-slate-600',
  }
  return map[status] || 'bg-slate-100 text-slate-600'
}

onMounted(fetchToday)
</script>

<template>
  <Card class="rounded-[1.5rem] border-none shadow-none bg-paper overflow-hidden">
    <CardContent class="p-4">
      <div v-if="isLoading" class="flex justify-center py-4">
        <Spinner class="w-5 h-5 text-slate-400" />
      </div>

      <template v-else>
        <!-- Header: total + go-to-today -->
        <div class="flex items-center justify-between mb-3">
          <div class="flex items-center gap-2">
            <div class="h-8 w-8 rounded-xl bg-slate-900 flex items-center justify-center">
              <Calendar class="w-4 h-4 text-white" />
            </div>
            <div>
              <p class="text-sm font-black text-slate-900">
                {{ total === 0 ? 'Nenhuma consulta hoje' : `${total} consulta${total > 1 ? 's' : ''} hoje` }}
              </p>
            </div>
          </div>
        </div>

        <!-- Next appointment highlight -->
        <div v-if="nextAppointment" class="rounded-xl bg-slate-50 p-3 mb-3 border border-slate-100">
          <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-1.5">Próxima consulta</p>
          <div class="flex items-center gap-2">
            <Clock class="w-3.5 h-3.5 text-slate-500" />
            <span class="text-sm font-bold text-slate-800">{{ formatTime(nextAppointment.start_time) }}</span>
            <span class="text-slate-300">—</span>
            <span class="text-sm font-bold text-slate-800 truncate">{{ nextAppointment.patient_name || nextAppointment.patient?.name || 'Paciente' }}</span>
            <Monitor v-if="nextAppointment.type === 'Online'" class="w-3.5 h-3.5 text-slate-400 shrink-0" />
            <MapPin v-else class="w-3.5 h-3.5 text-slate-400 shrink-0" />
          </div>
        </div>

        <!-- No appointments state -->
        <div v-if="total === 0" class="text-center py-3">
          <Users class="w-8 h-8 text-slate-300 mx-auto mb-2" />
          <p class="text-xs text-slate-400 font-medium">Dia livre. Aproveite!</p>
        </div>

        <!-- Status breakdown -->
        <div v-if="total > 0" class="flex flex-wrap gap-2">
          <span
            v-for="(count, status) in statusCounts"
            :key="status"
            v-show="count > 0"
            :class="['px-2.5 py-1 rounded-full text-[10px] font-bold', statusBadgeClass(status)]"
          >
            {{ count }} {{ STATUS_LABELS[status as keyof typeof STATUS_LABELS]?.toLowerCase() }}
          </span>
        </div>
      </template>
    </CardContent>
  </Card>
</template>
