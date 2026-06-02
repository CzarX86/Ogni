<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { X, Lock, Unlock, Zap, MoreHorizontal, Calendar, MousePointer2 } from 'lucide-vue-next'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Button } from '@/components/ui/button'

const props = withDefaults(defineProps<{
  startHour?: number,
  endHour?: number
}>(), {
  startHour: 7,
  endHour: 22
})

const model = defineModel<Record<string, Record<string, StateType>>>({ default: () => ({}) })

const STATES = {
  FREE: 'free',
  BLOCKED: 'blocked',
  FLEXIBLE: 'flexible',
  INACTIVE: 'inactive'
} as const

type StateType = typeof STATES[keyof typeof STATES]

const stateConfig: Record<StateType, { label: string, color: string, icon: any, description: string }> = {
  [STATES.FREE]: { 
    label: 'Livre', 
    color: 'from-emerald-400 to-emerald-600', 
    icon: Zap,
    description: 'Disponível para agendamentos'
  },
  [STATES.BLOCKED]: { 
    label: 'Bloqueado', 
    color: 'from-slate-400 to-slate-600', 
    icon: Lock,
    description: 'Horário indisponível e fixo'
  },
  [STATES.FLEXIBLE]: { 
    label: 'Flexível', 
    color: 'from-amber-400 to-amber-600', 
    icon: Unlock,
    description: 'Bloqueado mas negociável'
  },
  [STATES.INACTIVE]: { 
    label: 'Inativo', 
    color: 'bg-white/5 border-slate-200/30 border border-dashed text-slate-400', 
    icon: X,
    description: 'Fora do turno de atendimento'
  }
}

const daysLabels = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']
const fullDays = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo']
const workingHours = computed(() => {
  const start = props.startHour
  const end = props.endHour
  const hours = []
  for (let h = start; h <= end; h++) {
    hours.push(h)
  }
  return hours
})

const selectedSlots = ref<Set<string>>(new Set())
const isDragging = ref(false)
const dragStart = ref<{d: number, h: number} | null>(null)
const movedDuringDrag = ref(false)

const showFloatingMenu = ref(false)
const floatingMenuPos = ref({ x: 0, y: 0 })

const mouseX = ref(0)
const mouseY = ref(0)
const hoveredSlot = ref<{d: number, h: number} | null>(null)
const hoveredLegendState = ref<StateType | null>(null)

const handleMouseMove = (e: MouseEvent) => {
  mouseX.value = e.clientX
  mouseY.value = e.clientY
  if (isDragging.value) {
    movedDuringDrag.value = true
    showFloatingMenu.value = false
  }
}

const getSlotState = (d: number, h: number): StateType => {
  return (model.value[d.toString()]?.[h.toString()] as StateType) || STATES.INACTIVE
}


const onMouseDown = (d: number, h: number, event: MouseEvent) => {
  if (event.button !== 0) return

  const isMultiSelect = event.shiftKey || event.ctrlKey || event.metaKey
  const key = `${d}-${h}`

  // Menu visível + modificador: fecha menu, inicia drag para acumular slots
  if (showFloatingMenu.value && isMultiSelect) {
    showFloatingMenu.value = false
  }

  isDragging.value = true
  movedDuringDrag.value = false
  showFloatingMenu.value = false
  dragStart.value = { d, h }

  if (isMultiSelect && selectedSlots.value.has(key)) {
    selectedSlots.value.delete(key)
  } else {
    if (!isMultiSelect) {
      selectedSlots.value.clear()
    }
    selectedSlots.value.add(key)
  }
}

const onMouseEnter = (d: number, h: number) => {
  hoveredSlot.value = { d, h }
  hoveredLegendState.value = null // Clear legend tooltip when hovering slots
  if (isDragging.value) {
    selectedSlots.value.add(`${d}-${h}`)
  }
}

const deferredMenu = ref(false)

const onSlotClick = (d: number, h: number, event: MouseEvent) => {
  // Só dispara com Shift (modificador .shift no template).
  // Se menu já visível: onMouseDown já tratou o toggle — não faz nada extra.
  if (showFloatingMenu.value) return
  // Menu não visível e deferred continua true (modificador ainda pressionado): não mostrar.
  if (deferredMenu.value) return
  // Fallback: se onMouseUp não disparou (ex: mouse saiu da janela), mostra menu.
  showFloatingMenu.value = true
  floatingMenuPos.value = { x: event.clientX, y: event.clientY }
}

const onMouseUp = (event: MouseEvent) => {
  if (!isDragging.value) return

  isDragging.value = false
  dragStart.value = null

  const modifierActive = event.shiftKey || event.ctrlKey || event.metaKey

  if (selectedSlots.value.size > 0) {
    if (modifierActive) {
      deferredMenu.value = true
    } else {
      showFloatingMenu.value = true
      floatingMenuPos.value = { x: event.clientX, y: event.clientY }
    }
  }
}

const onKeyUp = (event: KeyboardEvent) => {
  if (!deferredMenu.value || selectedSlots.value.size === 0) return
  const isModifier = event.key === 'Shift' || event.key === 'Control' || event.key === 'Meta'
  if (isModifier) {
    showFloatingMenu.value = true
    floatingMenuPos.value = { x: mouseX.value, y: mouseY.value }
    deferredMenu.value = false
  }
}

onMounted(() => {
  window.addEventListener('mousemove', handleMouseMove)
  window.addEventListener('mouseup', onMouseUp)
  window.addEventListener('keyup', onKeyUp)
})
onUnmounted(() => {
  window.removeEventListener('mousemove', handleMouseMove)
  window.removeEventListener('mouseup', onMouseUp)
  window.removeEventListener('keyup', onKeyUp)
})

const selectDay = (d: number, event: MouseEvent) => {
  const isMultiSelect = event.shiftKey || event.ctrlKey || event.metaKey
  const dayKeys = workingHours.value.map(h => `${d}-${h}`)
  const allSelected = dayKeys.every(k => selectedSlots.value.has(k))

  if (showFloatingMenu.value && isMultiSelect) {
    showFloatingMenu.value = false
  }

  if (!isMultiSelect) {
    selectedSlots.value.clear()
    dayKeys.forEach(k => selectedSlots.value.add(k))
  } else if (allSelected) {
    dayKeys.forEach(k => selectedSlots.value.delete(k))
  } else {
    dayKeys.forEach(k => selectedSlots.value.add(k))
  }

  if (selectedSlots.value.size === 0) {
    showFloatingMenu.value = false
    deferredMenu.value = false
    return
  }

  if (isMultiSelect) {
    deferredMenu.value = true
  } else {
    deferredMenu.value = false
    showFloatingMenu.value = true
    floatingMenuPos.value = { x: event.clientX, y: event.clientY }
  }
}

const selectHour = (h: number, event: MouseEvent) => {
  const isMultiSelect = event.shiftKey || event.ctrlKey || event.metaKey
  const hourKeys: string[] = []
  for (let d = 0; d < 7; d++) hourKeys.push(`${d}-${h}`)
  const allSelected = hourKeys.every(k => selectedSlots.value.has(k))

  if (showFloatingMenu.value && isMultiSelect) {
    showFloatingMenu.value = false
  }

  if (!isMultiSelect) {
    selectedSlots.value.clear()
    hourKeys.forEach(k => selectedSlots.value.add(k))
  } else if (allSelected) {
    hourKeys.forEach(k => selectedSlots.value.delete(k))
  } else {
    hourKeys.forEach(k => selectedSlots.value.add(k))
  }

  if (selectedSlots.value.size === 0) {
    showFloatingMenu.value = false
    deferredMenu.value = false
    return
  }

  if (isMultiSelect) {
    deferredMenu.value = true
  } else {
    deferredMenu.value = false
    showFloatingMenu.value = true
    floatingMenuPos.value = { x: event.clientX, y: event.clientY }
  }
}

const updateBatch = (state: StateType) => {
  // Create a new object with deep copies to ensure reactivity
  const newModel: Record<string, Record<string, StateType>> = {}
  
  // First, copy all existing data
  Object.keys(model.value).forEach(d => {
    newModel[d] = { ...model.value[d] }
  })
  
  // Then update selected slots
  selectedSlots.value.forEach(key => {
    const parts = key.split('-')
    if (parts.length < 2) return
    
    const d = parts[0]
    const h = parts[1]
    
    if (d === undefined || h === undefined) return
    
    if (!newModel[d]) {
      newModel[d] = {}
    }
    newModel[d][h] = state
  })
  
  model.value = newModel
  selectedSlots.value.clear()
  showFloatingMenu.value = false
}

const getSlotClasses = (d: number, h: number) => {
  const state = getSlotState(d, h)
  const isSelected = selectedSlots.value.has(`${d}-${h}`)
  const config = stateConfig[state]
  return [
    'h-8 w-full rounded-lg transition-all duration-300 flex items-center justify-center cursor-pointer group relative overflow-hidden',
    state === STATES.INACTIVE ? config.color : `bg-gradient-to-br ${config.color} text-white shadow-sm`,
    isSelected ? 'ring-2 ring-emerald-500 scale-90 z-20' : 'hover:scale-[1.1] hover:z-10',
  ]
}
</script>

<template>
  <div class="flex flex-col gap-4 w-full mt-2 animate-fade-in-up">
    <!-- Header Controls -->
    <div class="flex items-center justify-between px-2 min-h-[40px]">
       <div class="flex items-center gap-2 overflow-x-auto pb-1 no-scrollbar">
         <div v-for="(cfg, state) in stateConfig" :key="state" 
              @mouseenter="[hoveredLegendState = state as StateType, hoveredSlot = null]"
              @mouseleave="hoveredLegendState = null"
              class="flex items-center gap-1.5 px-2.5 py-1 rounded-[1.25rem] bg-white/70 border border-white/40 shadow-sm cursor-help whitespace-nowrap transition-transform hover:scale-105 active:scale-95">
           <div :class="['w-2 h-2 rounded-full', state === 'inactive' ? 'border border-slate-400' : 'bg-gradient-to-br ' + cfg.color]"></div>
           <span class="text-[9px] font-black text-slate-700 uppercase tracking-tight">{{ cfg.label }}</span>
         </div>
       </div>
       
       <div v-if="selectedSlots.size > 0" class="flex items-center gap-2 animate-in fade-in zoom-in-95 ml-auto">
          <div class="px-3 py-1 rounded-[1.25rem] bg-emerald-50 border border-emerald-100 flex items-center gap-1.5 whitespace-nowrap">
            <MousePointer2 class="w-3 h-3 text-emerald-500" />
            <span class="text-[9px] font-black text-emerald-600 uppercase tracking-tighter">{{ selectedSlots.size }} Slots</span>
          </div>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button size="sm" class="rounded-full bg-slate-800 text-white gap-1.5 h-8 px-4 text-[10px] font-black uppercase shadow-md hover:bg-slate-700 hover:shadow-lg hover:-translate-y-px active:scale-95 transition-all duration-300">
                Definir <MoreHorizontal class="w-3 h-3" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" class="rounded-[1.25rem] p-2 border-none shadow-2xl glass min-w-[180px]">
              <DropdownMenuItem v-for="(cfg, state) in (stateConfig as any)" :key="state" @click="updateBatch(state as StateType)"
                                class="rounded-xl flex items-center gap-3 p-2.5 focus:bg-slate-50/50 cursor-pointer group">
                <div :class="['w-8 h-8 rounded-lg flex items-center justify-center text-white shadow-md', state === 'inactive' ? 'bg-slate-100 text-slate-400' : 'bg-gradient-to-br ' + cfg.color]">
                   <component :is="cfg.icon" class="w-4 h-4" />
                </div>
                <div class="flex flex-col">
                  <span class="font-black text-[11px] text-slate-800 uppercase tracking-tight">{{ cfg.label }}</span>
                </div>
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
          <button @click="selectedSlots.clear()" class="text-slate-400 font-black text-[9px] uppercase hover:text-red-500 px-2 transition-colors">Cancelar</button>
       </div>
    </div>

    <!-- The Grid -->
    <div class="bg-white/20 backdrop-blur-md rounded-[2rem] p-4 border border-white/40 shadow-inner relative overflow-hidden">
      <div class="grid grid-cols-[60px_repeat(7,1fr)] gap-1.5 select-none relative z-10">
        <div class="flex items-center justify-center"><Calendar class="w-4 h-4 text-slate-300" /></div>
        <div v-for="(label, d) in daysLabels" :key="label" @click="selectDay(d, $event)"
             class="py-2 rounded-[1.25rem] bg-white/70 border border-white/40 text-center cursor-pointer hover:bg-white hover:shadow-md transition-all group active:scale-95">
          <span class="block text-[10px] font-black text-slate-600 uppercase tracking-widest group-hover:text-slate-900">{{ label }}</span>
        </div>

        <template v-for="h in workingHours" :key="'row-'+h">
          <div @click="selectHour(h, $event)" class="flex items-center justify-end pr-3 cursor-pointer group">
            <span class="text-[11px] font-black text-slate-300 group-hover:text-slate-900 tracking-tighter">{{ h.toString().padStart(2, '0') }}:00</span>
          </div>
          <div v-for="dIdx in 7" :key="'cell-'+(dIdx-1)+'-'+h">
             <div :class="getSlotClasses(dIdx-1, h)" 
                  @mousedown.prevent="onMouseDown(dIdx-1, h, $event)"
                  @mouseenter="onMouseEnter(dIdx-1, h)"
                  @mouseleave="hoveredSlot = null"
                  @click.shift.stop="onSlotClick(dIdx-1, h, $event)">
                <component :is="stateConfig[getSlotState(dIdx-1, h)].icon" v-if="getSlotState(dIdx-1, h) !== STATES.INACTIVE" class="w-3.5 h-3.5 text-white/70" />
             </div>
          </div>
        </template>
      </div>
    </div>

    <!-- Floating Context Menu (Button Group) -->
    <Teleport to="body">
      <div v-if="showFloatingMenu && selectedSlots.size > 0" 
           class="fixed z-[10000] animate-in fade-in zoom-in-95 duration-300"
           :style="{ left: `${floatingMenuPos.x}px`, top: `${floatingMenuPos.y}px` }">
        <div class="flex items-center -translate-x-1/2 -translate-y-full mb-6 p-1.5 glass rounded-[1.25rem] shadow-2xl border border-white/50 backdrop-blur-xl">
          <div class="flex items-center bg-white/40 p-1 rounded-xl shadow-inner border border-white/20">
            <Button v-for="(cfg, state, index) in (stateConfig as any)" :key="'float-'+state" 
                    variant="ghost" 
                    size="sm"
                    @click="updateBatch(state as StateType)"
                    :title="cfg.label"
                    :class="[
                      'relative h-11 px-4 gap-2 rounded-lg transition-all duration-300 group overflow-hidden border-none',
                      'hover:bg-white/80 hover:shadow-sm active:scale-95',
                      index !== 0 ? 'ml-0.5' : ''
                    ]">
              <div :class="['w-7 h-7 rounded-lg flex items-center justify-center text-white shadow-sm transition-transform group-hover:scale-110', state === 'inactive' ? 'bg-slate-200 text-slate-400' : 'bg-gradient-to-br ' + cfg.color]">
                <component :is="cfg.icon" class="w-3.5 h-3.5" />
              </div>
              <span class="font-black text-[10px] text-slate-700 uppercase tracking-tighter">{{ cfg.label }}</span>
              
              <!-- Magnetic background effect on hover -->
              <div class="absolute inset-0 bg-white/0 group-hover:bg-white/10 transition-colors pointer-events-none"></div>
            </Button>
          </div>
          
          <div class="h-8 w-px bg-slate-200/50 mx-2"></div>
          
          <button @click="selectedSlots.clear()" 
                  class="p-2.5 rounded-xl hover:bg-red-50 text-slate-300 hover:text-red-500 transition-all active:scale-90"
                  title="Cancelar seleção">
            <X class="w-4 h-4" />
          </button>
        </div>
      </div>
    </Teleport>

    <!-- Magnetic Tooltip -->
    <Teleport to="body">
      <div v-if="hoveredSlot || hoveredLegendState" class="fixed pointer-events-none z-[9999] transition-all duration-100 ease-out" :style="{ left: `${mouseX + 12}px`, top: `${mouseY + 12}px` }">
        <div class="glass px-3 py-2 rounded-xl shadow-xl border border-white/50 flex flex-col gap-0.5 min-w-[120px] animate-in fade-in zoom-in-95">
          <template v-if="hoveredSlot">
            <div class="flex items-center justify-between w-full">
               <span class="text-[8px] font-black uppercase tracking-widest text-slate-400">{{ fullDays[hoveredSlot.d] }}</span>
               <span class="text-[8px] font-black text-slate-900">{{ hoveredSlot.h.toString().padStart(2, '0') }}:00</span>
            </div>
            <div class="flex items-center gap-1.5">
               <div :class="['w-1.5 h-1.5 rounded-full', getSlotState(hoveredSlot.d, hoveredSlot.h) === STATES.INACTIVE ? 'border border-slate-300' : 'bg-gradient-to-br ' + stateConfig[getSlotState(hoveredSlot.d, hoveredSlot.h)].color]"></div>
               <span class="font-black text-[10px] uppercase tracking-tight text-slate-800">{{ stateConfig[getSlotState(hoveredSlot.d, hoveredSlot.h)].label }}</span>
            </div>
          </template>
          <template v-else-if="hoveredLegendState">
            <div class="flex items-center gap-2">
               <div :class="['w-2 h-2 rounded-full', hoveredLegendState === 'inactive' ? 'border border-slate-300' : 'bg-gradient-to-br ' + stateConfig[hoveredLegendState].color]"></div>
               <span class="font-black text-[10px] uppercase tracking-tight text-slate-800">{{ stateConfig[hoveredLegendState].label }}</span>
            </div>
            <p class="text-[9px] text-slate-500 leading-tight mt-1">{{ stateConfig[hoveredLegendState].description }}</p>
          </template>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
.glass { background: rgba(255, 255, 255, 0.7); backdrop-filter: blur(12px) saturate(180%); }
.animate-fade-in-up { animation: fade-in-up 0.5s cubic-bezier(0.16, 1, 0.3, 1) forwards; }
@keyframes fade-in-up { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
.no-scrollbar::-webkit-scrollbar { display: none; }
.no-scrollbar { -ms-overflow-style: none; scrollbar-width: none; }
</style>
