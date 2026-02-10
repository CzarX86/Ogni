<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue'
import { getLocalTimeZone, today } from "@internationalized/date"
import { useRoute } from 'vue-router'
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
import { LayoutDashboard, Sparkles, CheckCircle, XCircle, UserX } from 'lucide-vue-next'
import TimelineWidget from '@/components/agenda/TimelineWidget.vue'

const route = useRoute()
useAuth()
const selectedDate = ref<any>(today(getLocalTimeZone()))
const appointments = ref<any[]>([])
const patients = ref<any[]>([])
const isLoading = ref(false)
const isScheduling = ref(false)
const isScheduleDialogOpen = ref(false)

const scheduleForm = ref({
  patient_id: '',
  start_time: '',
  type: localStorage.getItem('last_appointment_type') || 'Presencial',
  notes: ''
})

const fetchAppointments = async () => {
  try {
    isLoading.value = true
    const dateStr = selectedDate.value.toString()
    appointments.value = await api.get(`/appointments?date=${dateStr}`)
  } catch (error) {
    console.error('Failed to fetch appointments:', error)
  } finally {
    isLoading.value = false
  }
}

const appointmentMarkers = ref<Record<string, Array<{status: string}>>>({})

const getStatusColor = (status: string) => {
  switch(status) {
    case 'confirmed': return 'bg-emerald-500'
    case 'pending_confirmation': return 'bg-amber-500'
    case 'canceled': return 'bg-red-400'
    case 'completed': return 'bg-blue-500'
    case 'noshow': return 'bg-slate-400'
    default: return 'bg-slate-500'
  }
}

const fetchMonthAppointments = async () => {
    try {
        const date = selectedDate.value
        const year = date.year
        const month = date.month
        
        const start_date = `${year}-${String(month).padStart(2, '0')}-01`
        const lastDay = new Date(year, month, 0).getDate() 
        const end_date = `${year}-${String(month).padStart(2, '0')}-${lastDay}`

        const data = await api.get('/appointments', { params: { start_date, end_date } })
        
        const map: Record<string, Array<{status: string}>> = {}
        data.forEach((app: any) => {
             const d = app.start_time.split('T')[0]
             if (!map[d]) map[d] = []
             map[d].push({ status: app.status })
        })
        appointmentMarkers.value = map
    } catch (error) {
        console.error('Failed to fetch month appointments:', error)
    }
}

const hasAppointments = (date: any) => {
  const dateStr = date.toString()
  return (appointmentMarkers.value[dateStr]?.length || 0) > 0
}

const getAppointmentsForDate = (date: any) => {
  const dateStr = date.toString()
  return appointmentMarkers.value[dateStr] || []
}

const fetchPatients = async () => {
  try {
    patients.value = await api.get('/patients')
  } catch (error) {
    console.error('Failed to fetch patients:', error)
  }
}

const handleCreateAppointment = async () => {
  if (!scheduleForm.value.patient_id || !scheduleForm.value.start_time) return
  try {
    isScheduling.value = true
    const dateStr = selectedDate.value.toString()
    const startTime = `${dateStr}T${scheduleForm.value.start_time}:00`
    
    localStorage.setItem('last_appointment_type', scheduleForm.value.type)
    
    await api.post('/appointments', {
      patient_id: scheduleForm.value.patient_id,
      start_time: startTime,
      type: scheduleForm.value.type,
      notes: scheduleForm.value.notes
    })
    
    await fetchAppointments()
    await fetchMonthAppointments()
    isScheduleDialogOpen.value = false
    scheduleForm.value = { patient_id: '', start_time: '', type: scheduleForm.value.type, notes: '' }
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
  switch(status.toLowerCase()) {
    case 'pago': return 'bg-emerald-100 text-emerald-700'
    case 'confirmado': return 'bg-blue-100 text-blue-700'
    case 'cancelado': return 'bg-red-100 text-red-700'
    case 'faltou': return 'bg-amber-100 text-amber-700'
    default: return 'bg-slate-100 text-slate-600'
  }
}
const formatTime = (isoString: string) => {
  const d = new Date(isoString)
  return d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
}

onMounted(() => {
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
})

watch(tooltipVisible, (visible) => {
  if (!visible) {
    // Optional: reset pos or handle hide logic
  }
})

const showTooltip = (text: string) => {
  tooltipText.value = text
  tooltipVisible.value = true
}

const hideTooltip = () => {
  tooltipVisible.value = false
}
// -----------------------------

watch(selectedDate, (newDate, oldDate) => {
    fetchAppointments()
    if (!oldDate || newDate.month !== oldDate.month || newDate.year !== oldDate.year) {
        fetchMonthAppointments()
    }
})
</script>

<template>
  <main class="flex-1 flex flex-col gap-6 w-full max-w-5xl mx-auto">
    <header class="flex justify-between items-center animate-fade-in-up">
      <div>
        <h2 class="text-3xl font-bold text-slate-900 tracking-tight">Agenda</h2>
        <p class="text-slate-500 text-sm mt-1">Bem-vindo de volta.</p>
      </div>

      <Dialog v-model:open="isScheduleDialogOpen">
        <DialogTrigger asChild>
          <Button variant="neu" class="rounded-full px-6 bg-slate-900 text-white hover:bg-slate-800 hover:scale-105 active:scale-95 transition-all duration-300 shadow-lg" @click="isScheduleDialogOpen = true">Novo Agendamento</Button>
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
            <div class="grid grid-cols-2 gap-4">
              <div class="grid gap-2">
                <Label for="time">Horário</Label>
                <Input id="time" v-model="scheduleForm.start_time" type="time" class="rounded-xl border-none neu-input" />
              </div>
              <div class="grid gap-2">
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

    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8 px-4 md:px-0">
      <!-- Calendar Section (Bento Block) -->
      <Card class="lg:col-span-1 rounded-[2.5rem] border-none shadow-none neu-card bg-paper overflow-hidden flex flex-col items-center pt-8 hover:scale-[1.02] transition-all duration-700 animate-fade-in-up">
        <CardContent class="p-0 w-full max-w-[340px]">
          <Calendar v-model="selectedDate" class="rounded-3xl border-none p-0 mx-auto bg-transparent">
             <template #day-content="{ date }">
                <div v-if="hasAppointments(date)" class="absolute inset-0 pointer-events-none z-20 overflow-visible">
                   <div 
                     v-for="(appointment, idx) in getAppointmentsForDate(date).slice(0, 8)" 
                     :key="idx"
                     class="absolute top-1/2 left-1/2 w-1.5 h-1.5"
                     :style="{
                        transform: `translate(-50%, -50%) rotate(${(360 / Math.min(getAppointmentsForDate(date).length, 8)) * idx}deg) translateY(-15px)`
                     }"
                   >
                     <div :class="['w-full h-full rounded-full shadow-sm border border-white/20', getStatusColor(appointment.status)]"></div>
                   </div>
                </div>
             </template>
          </Calendar>
        </CardContent>
        <div class="mt-auto w-full border-t border-slate-200/20 p-6 bg-white/30 backdrop-blur-md">
           <div class="flex items-center justify-between">
             <div>
               <p class="text-[10px] uppercase font-black tracking-widest text-slate-400">Selecionado</p>
               <p class="text-xl font-bold text-slate-900 tracking-tight">{{ (selectedDate as any).day }} de {{ ['Jan','Fev','Mar','Abr','Mai','Jun','Jul','Ago','Set','Out','Nov','Dez'][(selectedDate as any).month - 1] }}</p>
             </div>
             <Button variant="neu" size="icon" class="rounded-full w-12 h-12 bg-slate-900 text-white shadow-lg hover:rotate-12 transition-transform" @click="selectedDate = today(getLocalTimeZone())">
                <span class="text-xs font-bold">Hoje</span>
             </Button>
           </div>
        </div>
      </Card>

      <!-- Sessions Section (Bento Block) -->
      <Card class="lg:col-span-2 rounded-[2.5rem] border-none shadow-none neu-card bg-paper hover:scale-[1.01] transition-all duration-700 delay-75 animate-fade-in-up overflow-hidden flex flex-col min-h-[500px]">
        <CardHeader class="flex flex-row items-center justify-between border-b border-slate-200/20 px-8 py-6">
          <div>
            <CardTitle class="text-2xl font-black tracking-tight text-slate-900">Sessões</CardTitle>
            <CardDescription class="text-slate-500 mt-1 font-medium">{{ appointments.length }} agendamentos para hoje</CardDescription>
          </div>
          <div class="h-12 w-12 rounded-[1.2rem] bg-slate-900 flex items-center justify-center text-white shadow-xl hover:scale-110 transition-transform duration-300">
            <LayoutDashboard class="w-6 h-6" />
          </div>
        </CardHeader>
        <CardContent class="flex-1 p-0 overflow-y-auto custom-scrollbar">
          <div v-if="isLoading" class="flex justify-center py-20"><Spinner class="w-10 h-10 text-slate-900" /></div>
          <div v-else-if="appointments.length === 0" class="flex flex-col items-center justify-center h-full py-20 opacity-60">
             <div class="w-24 h-24 bg-slate-100/50 rounded-full flex items-center justify-center mb-6 animate-pulse">
               <Sparkles class="w-10 h-10 text-slate-300" />
             </div>
             <p class="text-slate-400 font-bold text-lg">Dia Livre</p>
             <p class="text-slate-400 text-sm">Nenhum compromisso para hoje.</p>
          </div>
          <div v-else class="flex flex-col relative px-8 py-8">
            <div v-for="(app, index) in appointments" :key="app.id" class="relative pl-12 pb-10 last:pb-0 group">
               <div v-if="index !== appointments.length - 1" class="timeline-line group-hover:bg-slate-300 transition-colors"></div>
               <div class="timeline-dot bg-slate-900 group-hover:scale-150 transition-all duration-500 shadow-md"></div>
               <div class="absolute left-0 top-1.5 w-12 text-sm font-black text-slate-900 tracking-tighter">{{ formatTime(app.start_time) }}</div>
               <div class="bg-white/40 border border-white/20 p-6 rounded-[2rem] shadow-sm hover:shadow-2xl hover:bg-white/60 transition-all cursor-pointer group-hover:translate-x-2 duration-500 relative overflow-hidden group/card">
                 <div class="absolute top-0 right-0 w-24 h-24 bg-gradient-to-br from-slate-100/30 to-transparent rounded-bl-[3rem] pointer-events-none group-hover/card:scale-150 transition-transform duration-700"></div>
                 <div class="flex justify-between items-start">
                   <div class="flex items-center gap-4">
                     <div class="w-14 h-14 rounded-2xl bg-slate-900 text-white flex items-center justify-center font-bold text-xl shadow-xl group-hover:rotate-6 transition-transform duration-500">
                        {{ app.patient_name ? app.patient_name[0] : '?' }}
                     </div>
                     <div>
                       <h4 class="text-xl font-black text-slate-900 tracking-tight">{{ app.patient_name || 'Paciente' }}</h4>
                       <div class="flex items-center gap-2 mt-1">
                        <span :class="['px-3 py-1 rounded-full text-[10px] font-black uppercase tracking-widest shadow-sm', getStatusBadgeClass(app.status)]">
                          {{ app.status }}
                        </span>
                        <span class="px-3 py-1 rounded-full bg-slate-100/80 text-[10px] font-black uppercase tracking-widest text-slate-600 shadow-sm border border-slate-200/20">{{ app.type }}</span>
                       </div>
                     </div>
                   </div>
                   <div class="flex items-center gap-1 min-w-[124px] justify-end">
                      <div v-if="updatingId === app.id" class="px-4">
                        <Spinner class="w-4 h-4 text-slate-400" />
                      </div>
                      <template v-else>
                        <Button 
                          v-if="app.status.toLowerCase() !== 'pago'"
                          variant="ghost" 
                          size="icon" 
                          class="rounded-full text-emerald-500 hover:bg-emerald-50 hover:scale-110 active:scale-90 transition-all"
                          @mouseenter="showTooltip('Confirmar Pagamento')"
                          @mouseleave="hideTooltip"
                          @click.stop="handleUpdateStatus(app.id, 'Pago')"
                        >
                          <CheckCircle class="w-5 h-5" />
                        </Button>
                        <Button 
                          v-if="app.status.toLowerCase() !== 'faltou' && app.status.toLowerCase() !== 'pago'"
                          variant="ghost" 
                          size="icon" 
                          class="rounded-full text-amber-500 hover:bg-amber-50 hover:scale-110 active:scale-90 transition-all"
                          @mouseenter="showTooltip('Registrar Falta')"
                          @mouseleave="hideTooltip"
                          @click.stop="handleUpdateStatus(app.id, 'Faltou')"
                        >
                          <UserX class="w-5 h-5" />
                        </Button>
                        <Button 
                          v-if="app.status.toLowerCase() !== 'cancelado' && app.status.toLowerCase() !== 'pago'"
                          variant="ghost" 
                          size="icon" 
                          class="rounded-full text-red-400 hover:bg-red-50 hover:scale-110 active:scale-90 transition-all"
                          @mouseenter="showTooltip('Cancelar Sessão')"
                          @mouseleave="hideTooltip"
                          @click.stop="handleUpdateStatus(app.id, 'Cancelado')"
                        >
                          <XCircle class="w-5 h-5" />
                        </Button>
                      </template>
                   </div>
                 </div>
                 <p v-if="app.notes" class="mt-4 text-sm text-slate-500 pl-16 font-medium italic border-l-2 border-slate-100 ml-7">{{ app.notes }}</p>
               </div>
            </div>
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
        </CardContent>
      </Card>

    </div>

    <!-- Timeline Widget -->
    <TimelineWidget :selectedDate="selectedDate" />

  </main>
</template>

<style scoped>
:deep([data-slot="calendar-cell-trigger"]) {
  width: 2.75rem !important;
  height: 2.75rem !important;
  font-size: 0.95rem;
  position: relative;
  z-index: 10;
}

:deep([data-slot="calendar-cell"]) {
  padding: 1px !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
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
</style>
