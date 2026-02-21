<script setup lang="ts">
import { ref, watch, onMounted, computed, nextTick } from 'vue'
import { CalendarDate } from "@internationalized/date"
import { useRouter } from 'vue-router'
import { api } from '@/services/api'
import { Button } from '@/components/ui/button'
import { toast } from '@/components/ui/sonner'
import { HoverCard, HoverCardContent, HoverCardTrigger } from '@/components/ui/hover-card'
import { useAIAssistantTasks } from '@/composables/useAIAssistantTasks'

const props = defineProps<{
  selectedDate: CalendarDate
}>()
const router = useRouter()

const rangeAppointments = ref<any[]>([])
const daysRange = ref<Array<{ day: number, month: string, iso: string, date: Date, isToday: boolean }>>([])
const psSettings = ref<any>(null)
const workingHours = ref({ start: 7, end: 20 })
const defaultDurationMinutes = ref(50)
const scrollContainer = ref<HTMLElement | null>(null)
const { createTask, updateTask, registerTaskRequest, clearTaskRequest } = useAIAssistantTasks()

const STATUS = {
  CONFIRMED: 'confirmed',
  PENDING: 'pending_confirmation',
  CANCELED: 'canceled',
}

const STATES = {
  FREE: 'free',
  BLOCKED: 'blocked',
  FLEXIBLE: 'flexible',
  INACTIVE: 'inactive'
}

const stateConfig: Record<string, any> = {
  [STATES.FREE]: { color: 'bg-[#edf4e9]', label: 'Livre' },
  [STATES.BLOCKED]: { color: 'bg-[#e7decd]', label: 'Bloqueado' },
  [STATES.FLEXIBLE]: { color: 'bg-[#f7ecd7]', label: 'Flexível' },
  [STATES.INACTIVE]: { color: 'bg-transparent', label: '' }
}

const toLocalIso = (date: Date) => {
    const y = date.getFullYear()
    const m = String(date.getMonth() + 1).padStart(2, '0')
    const d = String(date.getDate()).padStart(2, '0')
    return `${y}-${m}-${d}`
}

const toCalendarIso = (date: CalendarDate | null | undefined) => {
    if (!date) return ''
    const y = date.year
    const m = String(date.month).padStart(2, '0')
    const d = String(date.day).padStart(2, '0')
    return `${y}-${m}-${d}`
}

const parseHour = (label: string | undefined, fallback: number) => {
    if (!label) return fallback
    const [hour] = label.split(':')
    const parsed = Number(hour)
    return Number.isFinite(parsed) ? parsed : fallback
}

const generateDays = () => {
    const base = props.selectedDate ? new Date(props.selectedDate.year, props.selectedDate.month - 1, props.selectedDate.day) : new Date()
    const days = []
    for (let i = -7; i <= 7; i++) {
        const d = new Date(base)
        d.setDate(base.getDate() + i)
        const isToday = d.toDateString() === new Date().toDateString()
        days.push({
            day: d.getDate(),
            month: d.toLocaleString('pt-BR', { month: 'short' }).replace('.', ''),
            iso: toLocalIso(d),
            date: d,
            isToday
        })
    }
    daysRange.value = days
}

const fetchSettings = async () => {
  try {
    const data = await api.get('/psychologists/settings')
    if (data) {
        psSettings.value = data
        defaultDurationMinutes.value = Number(data.consultation_duration_minutes || 50)
        updateVisibleHoursRange()
    }
  } catch (e) {
    console.error("Failed to fetch settings", e)
  }
}

const fetchRangeData = async () => {
    if (daysRange.value.length === 0) return
    const start = daysRange.value[0]?.iso
    const end = daysRange.value[daysRange.value.length - 1]?.iso
    try {
        const data = await api.get('/appointments/', { params: { start_date: start, end_date: end } })
        rangeAppointments.value = data
    } catch (e) {
        console.error("Timeline data fetch failed", e)
    }
}

const getSlotState = (dayIso: string, hour: number) => {
    if (!psSettings.value) return STATES.INACTIVE
    if (psSettings.value.availability_overrides?.[dayIso]?.[hour]) {
        return psSettings.value.availability_overrides[dayIso][hour]
    }
    const [yearPart, monthPart, dayPart] = dayIso.split('-')
    const safeYear = Number(yearPart) || new Date().getFullYear()
    const safeMonth = Number(monthPart) || 1
    const safeDay = Number(dayPart) || 1
    const d = new Date(safeYear, safeMonth - 1, safeDay)
    const dayOfWeek = (d.getDay() + 6) % 7
    return psSettings.value.availability?.[dayOfWeek.toString()]?.[hour.toString()] || STATES.INACTIVE
}

const updateVisibleHoursRange = () => {
    const fallbackStart = parseHour(psSettings.value?.working_hours?.start, 7)
    const fallbackEnd = Math.max(fallbackStart + 1, parseHour(psSettings.value?.working_hours?.end, fallbackStart + 1))
    if (!psSettings.value) {
        workingHours.value = { start: fallbackStart, end: fallbackEnd }
        return
    }

    const activeHours: number[] = []
    const targetDays = daysRange.value.length > 0
        ? daysRange.value
        : [{ iso: toCalendarIso(props.selectedDate) || toLocalIso(new Date()) }]

    for (const day of targetDays) {
        for (let hour = 0; hour <= 23; hour++) {
            const state = getSlotState(day.iso, hour)
            if (state !== STATES.INACTIVE) activeHours.push(hour)
        }
    }

    if (activeHours.length > 0) {
        const minHour = Math.max(0, Math.min(...activeHours))
        const maxHourExclusive = Math.max(minHour + 1, Math.min(24, Math.max(...activeHours) + 1))
        workingHours.value = {
            start: minHour,
            end: maxHourExclusive
        }
        return
    }

    workingHours.value = { start: fallbackStart, end: fallbackEnd }
}

const toggleAvailability = async (dayIso: string, hour: number) => {
    if (!psSettings.value) return
    const currentState = getSlotState(dayIso, hour)
    const cycle = [STATES.FREE, STATES.BLOCKED, STATES.FLEXIBLE, STATES.INACTIVE]
    const nextState = cycle[(cycle.indexOf(currentState as any) + 1) % cycle.length]
    
    if (!psSettings.value.availability_overrides) psSettings.value.availability_overrides = {}
    if (!psSettings.value.availability_overrides[dayIso]) psSettings.value.availability_overrides[dayIso] = {}
    psSettings.value.availability_overrides[dayIso][hour] = nextState
    
    try {
        await api.post('/psychologists/settings', psSettings.value)
        updateVisibleHoursRange()
    } catch (e) { console.error(e) }
}

const getBlockStyle = (app: any) => {
    const date = new Date(app.start_time)
    const startMinutes = date.getHours() * 60 + date.getMinutes()
    const rangeMin = Math.max((workingHours.value.end - workingHours.value.start) * 60, 60)
    const relativeStart = Math.max(0, startMinutes - (workingHours.value.start * 60))
    const leftPercent = Math.min((relativeStart / rangeMin) * 100, 99.5)
    
    const configuredDuration = Number(defaultDurationMinutes.value || 50)
    const explicitEnd = app.end_time ? new Date(app.end_time) : null
    const explicitDuration = explicitEnd ? (explicitEnd.getTime() - date.getTime()) / 60000 : 0
    const durationMin = explicitDuration > 0 ? explicitDuration : configuredDuration
    const rawWidthPercent = Math.max((durationMin / rangeMin) * 100, 1.2)
    const widthPercent = Math.min(rawWidthPercent, Math.max(2, 100 - leftPercent))
    
    return { 
        left: `${leftPercent}%`, 
        width: `${widthPercent}%`, 
        top: '50%',
        height: '32px',
        marginTop: '-16px'
    }
}

const getStatusColor = (status: string) => {
  switch((status || '').toLowerCase()) {
    case 'confirmed': return 'bg-[#e8f2e4] border-[#cde0c6] text-[#3f6d3b]'
    case 'pending_confirmation': return 'bg-[#fdf1dd] border-[#f2d8ac] text-[#8b621f]'
    case 'canceled': return 'bg-[#f9e8e3] border-[#f0c9bf] text-[#a34a39]'
    case 'pago': return 'bg-[#e8f2e4] border-[#cde0c6] text-[#3f6d3b]'
    case 'noshow': return 'bg-[#efe9db] border-[#ddceb0] text-[#756345]'
    default: return 'bg-[#efe8d9] border-[#dbc9a7] text-[#69583b]'
  }
}

const getAppsForDay = (isoDate: string) => {
    return rangeAppointments.value.filter(a => a.start_time.startsWith(isoDate))
        .sort((a,b) => new Date(a.start_time).getTime() - new Date(b.start_time).getTime())
}

const formatTime = (iso: string) => new Date(iso).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
const getConfirmationStatusLabel = (status: string) => {
    const normalized = (status || '').toLowerCase().trim()
    if (normalized === STATUS.CONFIRMED || normalized === 'pago') return 'Confirmado'
    if (normalized === STATUS.PENDING) return 'Pendente'
    if (normalized === STATUS.CANCELED) return 'Cancelado'
    return 'Em aberto'
}

const updateConfirmationStatus = async (appointmentId: string, status: string) => {
    try {
        await api.patch(`/appointments/${appointmentId}`, null, { params: { status } })
        await fetchRangeData()
        toast.success('Status da consulta atualizado.')
    } catch (e) {
        console.error('Failed to update confirmation status', e)
        toast.error('Não foi possível atualizar o status.')
    }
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
        await updateConfirmationStatus(app.id, STATUS.CANCELED)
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

const hourLabels = computed(() => {
    const labels = []
    for (let i = workingHours.value.start; i <= workingHours.value.end; i++) {
        labels.push(`${i.toString().padStart(2, '0')}:00`)
    }
    return labels
})

const scrollToSelectedDay = () => {
    if (!scrollContainer.value || !props.selectedDate) return

    const targetIso = toCalendarIso(props.selectedDate)
    const targetEl = scrollContainer.value.querySelector<HTMLElement>(`#day-${targetIso}`)
    if (!targetEl) return

    const container = scrollContainer.value
    const targetLeft = targetEl.offsetLeft - (container.clientWidth - targetEl.clientWidth) / 2
    container.scrollTo({
        left: Math.max(0, targetLeft),
        behavior: 'smooth'
    })
}

watch(() => props.selectedDate?.toString(), async () => {
    generateDays()
    updateVisibleHoursRange()
    await fetchRangeData()
    await nextTick()
    scrollToSelectedDay()
}, { immediate: true })

onMounted(async () => {
    await fetchSettings()
})

</script>

<template>
  <div class="timeline-shell w-full rounded-[2.5rem] p-3 md:p-4 relative overflow-hidden flex flex-col h-[560px] xl:h-[calc(100vh-168px)] animate-fade-in-up delay-150 transition-all duration-500">
      <!-- Header -->
      <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2.5 mb-3 px-1 md:px-2 flex-shrink-0">
          <h3 class="text-lg md:text-xl font-black text-[#1f2430] tracking-tight">Timeline</h3>
          <div class="flex gap-2 overflow-x-auto hide-scrollbar pb-1 max-w-full">
             <div class="flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#e9f3e5] border border-[#d4e5ca] shadow-sm">
                <div class="w-1.5 h-1.5 rounded-full bg-[#4d8d43] shadow-sm"></div>
                <span class="text-[10px] font-black text-[#3f6d3b] uppercase tracking-widest">Confirmado</span>
             </div>
             <div class="flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#fdf1dd] border border-[#f2d8ac] shadow-sm">
                <div class="w-1.5 h-1.5 rounded-full bg-[#de8b1e] shadow-sm"></div>
                <span class="text-[10px] font-black text-[#8b621f] uppercase tracking-widest">Pendente</span>
             </div>
             <div class="flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#efe6d3] border border-[#e1d1b0] shadow-sm">
                <span class="text-[10px] font-black text-[#7d6b4d] uppercase tracking-widest">{{ defaultDurationMinutes }} min padrão</span>
             </div>
          </div>
      </div>
      
      <!-- Continuous Scroll Container -->
      <div ref="scrollContainer" class="overflow-x-auto hide-scrollbar flex-1 relative flex items-center">
          <div class="flex gap-1.5 pl-1 md:pl-2 pr-1 md:pr-2 h-full items-center">
             <!-- Day Columns (Horizontal Blocks) -->
                 <div v-for="day in daysRange" :key="day.iso" :id="'day-' + day.iso"
                      class="timeline-day relative flex-shrink-0 h-full flex flex-col transition-all duration-500 rounded-[2rem] overflow-hidden border group shadow-sm"
                      :class="{
                        'ring-2 ring-[#ef8c2f]/35 bg-[#f7efdf] is-today': day.isToday,
                        'ring-1 ring-[#cfb890]': day.iso === selectedDate.toString()
                      }"
                      style="min-width: clamp(520px, 84vw, 760px);"
                 >
                 <!-- Day Header -->
                 <div class="h-10 md:h-11 flex items-center px-3 md:px-6 border-b border-[#e3d4b7] bg-[#f8f1e2] justify-between select-none">
                     <div class="flex items-baseline gap-3">
                        <span class="text-2xl font-black text-[#202531] tracking-tighter">{{ day.day }}</span>
                        <span class="text-xs font-black text-[#776c57] uppercase tracking-widest">{{ day.month }}</span>
                        <span class="text-[10px] uppercase tracking-widest text-[#9b8b6e] font-black ml-3 border-l border-[#ddcfb2] pl-3 leading-none">{{ day.date.toLocaleDateString('pt-BR', { weekday: 'long' }) }}</span>
                     </div>
                     <div v-if="day.isToday" class="flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-[#ffe8cb] text-[#b76d11]">
                        <span class="w-1.5 h-1.5 rounded-full bg-[#ef8c2f] animate-pulse"></span>
                        <span class="text-[9px] font-bold uppercase">Hoje</span>
                     </div>
                 </div>

                 <!-- Hour Header -->
                 <div class="h-5 relative w-full border-b border-[#e6d8bd] bg-[#f3ebda]">
                    <div v-for="(hour, index) in hourLabels.slice(0, -1)" :key="'h-'+hour" 
                         class="absolute top-0 bottom-0 flex items-center justify-center transform -translate-x-1/2 w-12"
                         :style="{ left: `${((index + 0.5) / (hourLabels.length - 1)) * 100}%` }"
                    >
                       <span class="text-[8px] font-bold text-[#9b8b6e] select-none">{{ hour }}</span>
                    </div>
                 </div>
                 
                 <!-- Time Grid & App Content -->
                 <div class="flex-1 relative w-full">
                     <!-- Availability Slots (Interactive Background) -->
                     <div class="absolute inset-0 flex bg-[#f8f1e5]">
                          <div v-for="(_, slotIdx) in hourLabels.slice(0, -1)" :key="'slot-'+slotIdx"
                              class="h-full border-r border-slate-200/20 transition-all duration-300 cursor-pointer group/slot relative overflow-hidden"
                              :class="stateConfig[getSlotState(day.iso, workingHours.start + slotIdx)]?.color"
                              :style="{ width: `${100 / (hourLabels.length - 1)}%` }"
                              @click="toggleAvailability(day.iso, workingHours.start + slotIdx)"
                         >
                            <!-- Visual indicator for Blocked/Inactive -->
                            <div v-if="getSlotState(day.iso, workingHours.start + slotIdx) === STATES.INACTIVE" 
                                 class="absolute inset-0 opacity-10 bg-[radial-gradient(#e2e8f0_1px,transparent_1px)] [background-size:4px_4px]"></div>
                            
                            <!-- Hover Tooltip -->
                            <div class="absolute inset-0 opacity-0 group-hover/slot:opacity-100 flex items-start justify-center pt-1 pointer-events-none transition-opacity bg-white/25 backdrop-blur-[1px]">
                                <span class="text-[7px] font-black text-[#756345] uppercase tracking-tighter">{{ stateConfig[getSlotState(day.iso, workingHours.start + slotIdx)]?.label }}</span>
                            </div>
                         </div>
                     </div>

                     <!-- Hour Markers (Foreground lines) -->
                     <div class="absolute inset-0 pointer-events-none z-10">
                         <div v-for="(hour, index) in hourLabels" :key="hour" 
                              class="absolute top-0 bottom-0 border-l border-[#d7c7a9]/80 border-dashed group-hover:border-[#ccb995] transition-colors"
                              :style="{ left: `${(index / (hourLabels.length - 1)) * 100}%` }"
                         >
                         </div>
                     </div>

                     <!-- Appointments -->
                     <div class="absolute inset-0 z-20 pointer-events-none">
                        <HoverCard v-for="app in getAppsForDay(day.iso)" :key="app.id" :open-delay="120">
                          <HoverCardTrigger asChild>
                            <div
                              class="timeline-pill absolute rounded-lg border text-left cursor-pointer transition-all hover:shadow-xl flex items-center px-2.5 shadow-sm overflow-hidden border-l-4 pointer-events-auto gap-2"
                              :class="getStatusColor(app.status)"
                              :style="getBlockStyle(app)"
                            >
                              <div class="font-bold text-xs leading-tight truncate shadow-sm flex-1">{{ app.patient_name || 'Paciente' }}</div>
                              <span class="text-[10px] font-bold opacity-80 whitespace-nowrap">{{ formatTime(app.start_time) }}</span>
                            </div>
                          </HoverCardTrigger>
                          <HoverCardContent class="w-[320px] rounded-[1.5rem] border border-[#e4d6bb] bg-[#fffaf0] p-0 shadow-2xl">
                            <div class="border-b border-[#e4d6bb] px-4 py-3">
                              <p class="text-sm font-black text-[#1f2430] truncate">{{ app.patient_name || 'Paciente' }}</p>
                              <p class="text-[10px] font-bold uppercase tracking-widest text-[#7b6a4b] mt-1">
                                {{ formatTime(app.start_time) }} • {{ getConfirmationStatusLabel(app.status) }}
                              </p>
                            </div>
                            <div class="p-3 space-y-2">
                              <div class="rounded-xl bg-[#f4ebd8] p-2.5">
                                <p class="text-[10px] font-black uppercase tracking-widest text-[#7b6a4b]">Confirmação da consulta</p>
                                <div class="mt-2 flex gap-2">
                                  <Button size="sm" variant="outline" class="h-8 rounded-full text-xs" @click="updateConfirmationStatus(app.id, STATUS.CONFIRMED)">Confirmado</Button>
                                  <Button size="sm" variant="outline" class="h-8 rounded-full text-xs" @click="updateConfirmationStatus(app.id, STATUS.PENDING)">Pendente</Button>
                                </div>
                              </div>
                              <div class="rounded-xl bg-[#f4ebd8] p-2.5">
                                <p class="text-[10px] font-black uppercase tracking-widest text-[#7b6a4b]">Assistente IA</p>
                                <div class="mt-2 flex flex-col gap-2">
                                  <Button size="sm" variant="outline" class="h-8 rounded-full text-xs justify-start" @click="sendAiNegotiation(app)">
                                    Negociar novo horário com IA
                                  </Button>
                                  <Button size="sm" variant="outline" class="h-8 rounded-full text-xs justify-start" @click="sendAiCancelOnly(app)">
                                    Cancelar agora, remarcar depois
                                  </Button>
                                </div>
                              </div>
                              <Button size="sm" variant="neu" class="h-9 rounded-full w-full text-xs" @click="openPreConsultation(app)">
                                Abrir pré-consulta no prontuário
                              </Button>
                            </div>
                          </HoverCardContent>
                        </HoverCard>
                     </div>
                 </div>
             </div>
          </div>
      </div>
  </div>
</template>

<style scoped>
.timeline-shell {
    background:
      radial-gradient(130% 140% at 8% 0%, rgba(255, 255, 255, 0.52) 0%, rgba(255, 255, 255, 0) 42%),
      linear-gradient(145deg, #f4eee1 0%, #efe5d2 100%);
    border: 1px solid #eadcc2;
    box-shadow: 0 30px 70px -45px rgba(112, 90, 43, 0.45);
}

.timeline-day {
    background: linear-gradient(145deg, #f7f0df 0%, #f2e8d5 100%);
    border-color: #e5d6b9;
}

.timeline-pill {
    box-shadow: 0 16px 26px -20px rgba(89, 69, 28, 0.55);
}

.hide-scrollbar::-webkit-scrollbar {
    display: none;
}
.hide-scrollbar {
    -ms-overflow-style: none;
    scrollbar-width: none;
}
</style>
