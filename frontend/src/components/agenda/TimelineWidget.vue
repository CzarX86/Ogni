<script setup lang="ts">
import { ref, watch, onMounted, computed, nextTick } from 'vue'
import { CalendarDate } from "@internationalized/date"
import { api } from '@/services/api'

const props = defineProps<{
  selectedDate: CalendarDate
}>()

const loading = ref(true)
const rangeAppointments = ref<any[]>([])
const daysRange = ref<Array<{ day: number, month: string, iso: string, date: Date, isToday: boolean }>>([])
const psSettings = ref<any>(null)
const workingHours = ref({ start: 7, end: 20 })
const scrollContainer = ref<HTMLElement | null>(null)

const STATES = {
  FREE: 'free',
  BLOCKED: 'blocked',
  FLEXIBLE: 'flexible',
  INACTIVE: 'inactive'
}

const stateConfig: Record<string, any> = {
  [STATES.FREE]: { color: 'bg-emerald-500/5', label: 'Livre' },
  [STATES.BLOCKED]: { color: 'bg-slate-300/40', label: 'Bloqueado' },
  [STATES.FLEXIBLE]: { color: 'bg-amber-500/10', label: 'Flexível' },
  [STATES.INACTIVE]: { color: 'bg-transparent', label: '' }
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
            iso: d.toISOString().split('T')[0] as string,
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
        if (data.working_hours?.start) {
            const [startH] = data.working_hours.start.split(':')
            const [endH] = data.working_hours.end.split(':')
            workingHours.value = { start: parseInt(startH), end: parseInt(endH) }
        }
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
    } finally {
        loading.value = false
    }
}

const getSlotState = (dayIso: string, hour: number) => {
    if (!psSettings.value) return STATES.INACTIVE
    if (psSettings.value.availability_overrides?.[dayIso]?.[hour]) {
        return psSettings.value.availability_overrides[dayIso][hour]
    }
    const d = new Date(dayIso + 'T00:00:00')
    const dayOfWeek = (d.getDay() + 6) % 7
    return psSettings.value.availability?.[dayOfWeek.toString()]?.[hour.toString()] || STATES.FREE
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
    } catch (e) { console.error(e) }
}

const getBlockStyle = (app: any) => {
    const date = new Date(app.start_time)
    const startMinutes = date.getHours() * 60 + date.getMinutes()
    const rangeMin = (workingHours.value.end - workingHours.value.start) * 60
    const relativeStart = Math.max(0, startMinutes - (workingHours.value.start * 60))
    const leftPercent = (relativeStart / rangeMin) * 100
    
    const end = app.end_time ? new Date(app.end_time) : new Date(date.getTime() + 50*60000)
    const durationMin = (end.getTime() - date.getTime()) / 60000
    const widthPercent = (durationMin / rangeMin) * 100
    
    return { 
        left: `${leftPercent}%`, 
        width: `${widthPercent}%`, 
        top: '50%',
        height: '32px',
        marginTop: '-16px'
    }
}

const getStatusColor = (status: string) => {
  switch(status) {
    case 'confirmed': return 'bg-emerald-100 border-emerald-200 text-emerald-700'
    case 'pending_confirmation': return 'bg-amber-100 border-amber-200 text-amber-700'
    case 'canceled': return 'bg-red-50 border-red-100 text-red-400'
    default: return 'bg-blue-100 border-blue-200 text-blue-700'
  }
}

const getAppsForDay = (isoDate: string) => {
    return rangeAppointments.value.filter(a => a.start_time.startsWith(isoDate))
        .sort((a,b) => new Date(a.start_time).getTime() - new Date(b.start_time).getTime())
}

const formatTime = (iso: string) => new Date(iso).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })

const hourLabels = computed(() => {
    const labels = []
    for (let i = workingHours.value.start; i <= workingHours.value.end; i++) {
        labels.push(`${i.toString().padStart(2, '0')}:00`)
    }
    return labels
})

watch(() => props.selectedDate, async (newVal) => {
    generateDays()
    await fetchRangeData()
    await nextTick()
    if (scrollContainer.value && newVal) {
        const el = scrollContainer.value.querySelector(`#day-${newVal.toString()}`)
        if (el) el.scrollIntoView({ behavior: 'smooth', inline: 'start' })
    }
}, { immediate: true })

onMounted(async () => {
    await fetchSettings()
})

</script>

<template>
  <div class="w-full bg-white/40 backdrop-blur-xl rounded-[2.5rem] p-8 mt-8 border border-white/40 shadow-xl relative overflow-hidden flex flex-col h-[520px] animate-fade-in-up delay-150 glass hover:scale-[1.01] transition-all duration-700">
      <!-- Header -->
      <div class="flex items-center justify-between mb-4 px-2 flex-shrink-0">
          <h3 class="text-2xl font-black text-slate-900 tracking-tight">Timeline</h3>
          <div class="flex gap-2">
             <div class="flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-100/50 border border-emerald-200/50 shadow-sm">
                <div class="w-1.5 h-1.5 rounded-full bg-emerald-500 shadow-sm"></div>
                <span class="text-[10px] font-black text-emerald-700 uppercase tracking-widest">Confirmado</span>
             </div>
             <div class="flex items-center gap-1.5 px-3 py-1 rounded-full bg-amber-100/50 border border-amber-200/50 shadow-sm">
                <div class="w-1.5 h-1.5 rounded-full bg-amber-500 shadow-sm"></div>
                <span class="text-[10px] font-black text-amber-700 uppercase tracking-widest">Pendente</span>
             </div>
          </div>
      </div>
      
      <!-- Continuous Scroll Container -->
      <div class="overflow-x-auto hide-scrollbar flex-1 relative flex items-center" ref="scrollContainer">
          <div class="flex gap-1 pl-4 pr-4 h-full items-center">
             <!-- Day Columns (Horizontal Blocks) -->
             <div v-for="day in daysRange" :key="day.iso" :id="'day-' + day.iso"
                  class="relative flex-shrink-0 h-full flex flex-col transition-all duration-500 rounded-[2rem] overflow-hidden border border-slate-200/30 bg-white/30 backdrop-blur-sm hover:bg-white/50 group shadow-sm"
                  :class="{'ring-2 ring-slate-900/10 bg-slate-50/40 is-today': day.isToday}"
                  style="min-width: 850px;"
             >
                 <!-- Day Header -->
                 <div class="h-12 flex items-center px-8 border-b border-slate-200/20 bg-white/40 backdrop-blur-md justify-between select-none">
                     <div class="flex items-baseline gap-3">
                        <span class="text-2xl font-black text-slate-900 tracking-tighter">{{ day.day }}</span>
                        <span class="text-xs font-black text-slate-500 uppercase tracking-widest">{{ day.month }}</span>
                        <span class="text-[10px] uppercase tracking-widest text-slate-400 font-black ml-3 border-l border-slate-200 pl-3 leading-none">{{ day.date.toLocaleDateString('pt-BR', { weekday: 'long' }) }}</span>
                     </div>
                     <div v-if="day.isToday" class="flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-600">
                        <span class="w-1.5 h-1.5 rounded-full bg-indigo-500 animate-pulse"></span>
                        <span class="text-[9px] font-bold uppercase">Hoje</span>
                     </div>
                 </div>

                 <!-- Hour Header -->
                 <div class="h-6 relative w-full border-b border-slate-200/30 bg-slate-50/10">
                    <div v-for="(hour, index) in hourLabels.slice(0, -1)" :key="'h-'+hour" 
                         class="absolute top-0 bottom-0 flex items-center justify-center transform -translate-x-1/2 w-12"
                         :style="{ left: `${((index + 0.5) / (hourLabels.length - 1)) * 100}%` }"
                    >
                       <span class="text-[9px] font-bold text-slate-400 select-none">{{ hour }}</span>
                    </div>
                 </div>
                 
                 <!-- Time Grid & App Content -->
                 <div class="flex-1 relative w-full">
                     <!-- Availability Slots (Interactive Background) -->
                     <div class="absolute inset-0 flex bg-slate-50/5">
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
                            <div class="absolute inset-0 opacity-0 group-hover/slot:opacity-100 flex items-start justify-center pt-1 pointer-events-none transition-opacity bg-white/20 backdrop-blur-[1px]">
                                <span class="text-[7px] font-black text-slate-500 uppercase tracking-tighter">{{ stateConfig[getSlotState(day.iso, workingHours.start + slotIdx)]?.label }}</span>
                            </div>
                         </div>
                     </div>

                     <!-- Hour Markers (Foreground lines) -->
                     <div class="absolute inset-0 pointer-events-none z-10">
                         <div v-for="(hour, index) in hourLabels" :key="hour" 
                              class="absolute top-0 bottom-0 border-l border-slate-300/30 border-dashed group-hover:border-slate-300/50 transition-colors"
                              :style="{ left: `${(index / (hourLabels.length - 1)) * 100}%` }"
                         >
                         </div>
                     </div>

                     <!-- Appointments -->
                     <div class="absolute inset-0 z-20 pointer-events-none">
                         <div v-for="app in getAppsForDay(day.iso)" :key="app.id" 
                              class="absolute rounded-lg border text-left cursor-pointer transition-all hover:scale-[1.01] hover:shadow-xl backdrop-blur-md flex items-center px-3 shadow-sm overflow-hidden border-l-4 pointer-events-auto gap-2"
                              :class="getStatusColor(app.status)"
                              :style="getBlockStyle(app)"
                         >
                            <span class="text-[10px] font-bold opacity-80 whitespace-nowrap">{{ formatTime(app.start_time) }}</span>
                            <div class="font-bold text-xs leading-tight truncate shadow-sm flex-1">{{ app.patient_name || 'Paciente' }}</div>
                         </div>
                     </div>
                 </div>
             </div>
          </div>
      </div>
  </div>
</template>

<style scoped>
.hide-scrollbar::-webkit-scrollbar {
    display: none;
}
.hide-scrollbar {
    -ms-overflow-style: none;
    scrollbar-width: none;
}
</style>
