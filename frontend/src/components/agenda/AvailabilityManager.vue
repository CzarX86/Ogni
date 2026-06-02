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

const isExpanded = ref(false)

const showFloatingMenu = ref(false)
const floatingMenuPos = ref({ x: 0, y: 0 })

const mouseX = ref(0)
const mouseY = ref(0)
const hoveredSlot = ref<{d: number, h: number} | null>(null)
const hoveredLegendState = ref<StateType | null>(null)

const onGlobalMouseDown = (e: MouseEvent) => {
  const target = e.target as HTMLElement
  if (showFloatingMenu.value && !target.closest('.floating-menu-container') && !target.closest('.grid-cell') && !target.closest('.grid-header')) {
    showFloatingMenu.value = false
    deferredMenu.value = false
  }
}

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
  window.addEventListener('mousedown', onGlobalMouseDown)
  window.addEventListener('keyup', onKeyUp)
})
onUnmounted(() => {
  window.removeEventListener('mousemove', handleMouseMove)
  window.removeEventListener('mouseup', onMouseUp)
  window.removeEventListener('mousedown', onGlobalMouseDown)
  window.removeEventListener('keyup', onKeyUp)
})

const onDayMouseDown = (d: number, event: MouseEvent) => {
  if (event.button !== 0) return
  const isMultiSelect = event.shiftKey || event.ctrlKey || event.metaKey
  
  if (showFloatingMenu.value && isMultiSelect) {
    showFloatingMenu.value = false
  }
  
  isDragging.value = true
  movedDuringDrag.value = false
  showFloatingMenu.value = false
  dragStart.value = { d, h: -1 }
  
  const dayKeys = workingHours.value.map(h => `${d}-${h}`)
  const allSelected = dayKeys.every(k => selectedSlots.value.has(k))

  if (!isMultiSelect) {
    selectedSlots.value.clear()
    dayKeys.forEach(k => selectedSlots.value.add(k))
  } else if (allSelected) {
    dayKeys.forEach(k => selectedSlots.value.delete(k))
  } else {
    dayKeys.forEach(k => selectedSlots.value.add(k))
  }
}

const onDayMouseEnter = (d: number) => {
  if (isDragging.value && dragStart.value?.h === -1) {
    const dayKeys = workingHours.value.map(h => `${d}-${h}`)
    dayKeys.forEach(k => selectedSlots.value.add(k))
  }
}

const onHourMouseDown = (h: number, event: MouseEvent) => {
  if (event.button !== 0) return
  const isMultiSelect = event.shiftKey || event.ctrlKey || event.metaKey
  
  if (showFloatingMenu.value && isMultiSelect) {
    showFloatingMenu.value = false
  }
  
  isDragging.value = true
  movedDuringDrag.value = false
  showFloatingMenu.value = false
  dragStart.value = { d: -1, h }
  
  const hourKeys = Array.from({length: 7}, (_, d) => `${d}-${h}`)
  const allSelected = hourKeys.every(k => selectedSlots.value.has(k))

  if (!isMultiSelect) {
    selectedSlots.value.clear()
    hourKeys.forEach(k => selectedSlots.value.add(k))
  } else if (allSelected) {
    hourKeys.forEach(k => selectedSlots.value.delete(k))
  } else {
    hourKeys.forEach(k => selectedSlots.value.add(k))
  }
}

const onHourMouseEnter = (h: number) => {
  if (isDragging.value && dragStart.value?.d === -1) {
    const hourKeys = Array.from({length: 7}, (_, d) => `${d}-${h}`)
    hourKeys.forEach(k => selectedSlots.value.add(k))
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

const getSlotClasses = (d: number, h: number, isPreview = false) => {
  const state = getSlotState(d, h)
  const isSelected = selectedSlots.value.has(`${d}-${h}`)
  const config = stateConfig[state]
  
  if (isPreview) {
    return [
      'h-full w-full rounded-sm transition-all duration-300 flex items-center justify-center opacity-80',
      state === STATES.INACTIVE ? 'bg-slate-100/50' : `bg-gradient-to-br ${config.color}`,
    ]
  }

  return [
    'grid-cell h-full w-full rounded-lg transition-all duration-300 flex items-center justify-center cursor-pointer group relative overflow-hidden',
    state === STATES.INACTIVE ? config.color : `bg-gradient-to-br ${config.color} text-white shadow-sm`,
    isSelected ? 'ring-[3px] ring-indigo-500 ring-offset-1 z-20 brightness-110 shadow-md scale-[0.92]' : 'hover:scale-[1.05] hover:z-10',
  ]
}
</script>

<template>
  <div class="flex flex-col gap-4 w-full mt-2 animate-fade-in-up">
    <!-- PREVIEW MODE -->
    <div v-if="!isExpanded" class="flex flex-col gap-4">
      <!-- Header Controls -->
      <div class="flex items-center justify-between px-2">
         <div class="flex items-center gap-2">
           <div v-for="(cfg, state) in stateConfig" :key="state" 
                @mouseenter="[hoveredLegendState = state as StateType, hoveredSlot = null]"
                @mouseleave="hoveredLegendState = null"
                class="flex items-center gap-1.5 px-2 py-1 rounded-full shadow-sm cursor-help transition-transform hover:scale-105 border bg-white"
                :class="state === 'inactive' ? 'border-slate-200/80 text-slate-400' : 'border-slate-100 text-slate-700'">
             <div class="flex items-center justify-center w-5 h-5 rounded-full"
                  :class="state === 'inactive' ? 'bg-slate-100 text-slate-400' : 'bg-gradient-to-br ' + cfg.color + ' text-white'">
               <component :is="cfg.icon" class="w-2.5 h-2.5" />
             </div>
             <span class="text-[9px] font-black uppercase tracking-tight pr-1">{{ cfg.label }}</span>
           </div>
         </div>
          <Button variant="neu" size="sm" class="rounded-full font-bold px-4 text-slate-700 hover:text-indigo-600" @click="isExpanded = true">
            <MousePointer2 class="w-3.5 h-3.5 mr-1.5 text-indigo-500" />
            <span>Editar Grade</span>
          </Button>
      </div>

      <!-- Read-only Compressed Grid -->
      <div class="bg-slate-50/50 rounded-[2rem] p-4 border border-slate-200/50 h-[350px] flex flex-col hover:border-indigo-300 hover:shadow-md transition-all cursor-pointer group" @click="isExpanded = true">
        <div class="grid grid-cols-[40px_repeat(7,1fr)] gap-1 select-none h-full"
             :style="{ gridTemplateRows: `auto repeat(${workingHours.length}, minmax(0, 1fr))` }">
          <div class="flex items-center justify-center"><Calendar class="w-3 h-3 text-slate-300" /></div>
          <div v-for="label in daysLabels" :key="label" class="py-1 text-center flex items-center justify-center">
            <span class="block text-[8px] font-black text-slate-400 uppercase tracking-widest">{{ label }}</span>
          </div>

          <template v-for="h in workingHours" :key="'preview-row-'+h">
            <div class="flex items-center justify-end pr-2">
              <span class="text-[9px] font-black text-slate-300">{{ h.toString().padStart(2, '0') }}h</span>
            </div>
            <div v-for="dIdx in 7" :key="'preview-cell-'+(dIdx-1)+'-'+h">
               <div :class="getSlotClasses(dIdx-1, h, true)">
                  <component :is="stateConfig[getSlotState(dIdx-1, h)].icon" v-if="getSlotState(dIdx-1, h) !== STATES.INACTIVE" class="w-2.5 h-2.5 text-white/80" />
               </div>
            </div>
          </template>
        </div>
      </div>
    </div>

    <!-- MODAL MODE (Teleport) -->
    <Teleport to="body">
      <div v-if="isExpanded" class="fixed inset-0 z-[100] bg-slate-900/60 backdrop-blur-sm flex p-4 sm:p-6 animate-in fade-in duration-300">
        <div class="bg-slate-50 w-full max-w-6xl rounded-[2.5rem] shadow-2xl relative flex flex-col mx-auto h-full border border-white/20 animate-in zoom-in-95 duration-300 overflow-hidden">
          
          <div class="px-6 py-4 border-b border-slate-200/50 flex items-center justify-between bg-slate-50/90 backdrop-blur-md z-30 shrink-0">
            <div>
              <h2 class="text-xl font-bold text-slate-800">Editor de Disponibilidade</h2>
              <p class="text-slate-500 text-xs mt-1">Selecione os horários para marcá-los como livres ou bloqueados.</p>
            </div>
            <Button variant="outline" class="rounded-full h-10 px-6 gap-2 border-slate-200 hover:bg-slate-100" @click="isExpanded = false; selectedSlots.clear(); showFloatingMenu = false">
              <X class="w-4 h-4" />
              <span>Concluir</span>
            </Button>
          </div>

          <div class="p-4 sm:p-6 bg-white/50 flex-1 flex flex-col min-h-0">
            <!-- Header Controls -->
            <div class="flex items-center justify-between px-2 mb-4 shrink-0">
               <div class="flex items-center gap-2 overflow-x-auto pb-1 no-scrollbar">
                 <div v-for="(cfg, state) in stateConfig" :key="state" 
                      @mouseenter="[hoveredLegendState = state as StateType, hoveredSlot = null]"
                      @mouseleave="hoveredLegendState = null"
                      class="flex items-center gap-1.5 px-2 py-1 rounded-full shadow-sm cursor-help transition-transform hover:scale-105 border bg-white"
                      :class="state === 'inactive' ? 'border-slate-200/80 text-slate-400' : 'border-slate-100 text-slate-700'">
                   <div class="flex items-center justify-center w-5 h-5 rounded-full"
                        :class="state === 'inactive' ? 'bg-slate-100 text-slate-400' : 'bg-gradient-to-br ' + cfg.color + ' text-white'">
                     <component :is="cfg.icon" class="w-2.5 h-2.5" />
                   </div>
                   <span class="text-[9px] font-black uppercase tracking-tight pr-1">{{ cfg.label }}</span>
                 </div>
               </div>
            </div>

            <!-- The Grid (No internal scroll) -->
            <div class="bg-white rounded-[2rem] p-4 sm:p-6 border border-slate-100 shadow-sm flex-1 flex flex-col min-h-0 relative">
              <div class="grid grid-cols-[60px_repeat(7,1fr)] gap-2 select-none relative z-10 h-full"
                   :style="{ gridTemplateRows: `auto repeat(${workingHours.length}, minmax(0, 1fr))` }">
                <div class="flex items-center justify-center"><Calendar class="w-5 h-5 text-slate-300" /></div>
                <div v-for="(label, d) in daysLabels" :key="label" @mousedown="onDayMouseDown(d, $event)" @mouseenter="onDayMouseEnter(d)"
                     class="grid-header rounded-[1.25rem] bg-slate-50 border border-slate-100 flex items-center justify-center cursor-pointer hover:bg-indigo-50 hover:border-indigo-100 hover:text-indigo-600 transition-all group active:scale-95">
                  <span class="block text-xs font-black text-slate-500 uppercase tracking-widest group-hover:text-indigo-600">{{ label }}</span>
                </div>

                <template v-for="h in workingHours" :key="'row-'+h">
                  <div @mousedown="onHourMouseDown(h, $event)" @mouseenter="onHourMouseEnter(h)" class="grid-header flex items-center justify-end pr-4 cursor-pointer group">
                    <span class="text-xs font-black text-slate-400 group-hover:text-indigo-600 tracking-tighter">{{ h.toString().padStart(2, '0') }}:00</span>
                  </div>
                  <div v-for="dIdx in 7" :key="'cell-'+(dIdx-1)+'-'+h">
                     <div :class="getSlotClasses(dIdx-1, h)" 
                          @mousedown.prevent="onMouseDown(dIdx-1, h, $event)"
                          @mouseenter="onMouseEnter(dIdx-1, h)"
                          @mouseleave="hoveredSlot = null"
                          @click.shift.stop="onSlotClick(dIdx-1, h, $event)">
                        <component :is="stateConfig[getSlotState(dIdx-1, h)].icon" v-if="getSlotState(dIdx-1, h) !== STATES.INACTIVE" class="w-4 h-4 text-white/70" />
                     </div>
                  </div>
                </template>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Teleport>

    <!-- Floating Context Menu (Button Group) -->
    <Teleport to="body">
      <div v-if="showFloatingMenu && selectedSlots.size > 0" 
           class="fixed z-[10000] animate-in fade-in zoom-in-95 duration-300 pointer-events-none"
           :style="{ left: `${floatingMenuPos.x}px`, top: `${floatingMenuPos.y}px` }">
        <div class="floating-menu-container flex items-center justify-center -translate-x-1/2 -translate-y-full mb-4 p-2 glass rounded-full shadow-2xl border border-white/40 backdrop-blur-xl pointer-events-auto gap-2">
            <button v-for="(cfg, state) in stateConfig" :key="'float-'+state"
                    @click="updateBatch(state as StateType)"
                    class="relative group flex items-center justify-center w-10 h-10 rounded-full transition-all duration-300 hover:scale-110 active:scale-95 shadow-sm"
                    :class="state === 'inactive' ? 'bg-slate-100 text-slate-400 hover:bg-slate-200 border border-slate-200/50' : 'bg-gradient-to-br ' + cfg.color + ' text-white hover:shadow-md'">
               <component :is="cfg.icon" class="w-4 h-4" />
               <!-- Hover tooltip -->
               <div class="absolute bottom-full mb-3 px-3 py-1.5 bg-slate-800 text-white text-[10px] font-black uppercase tracking-widest rounded-lg opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap pointer-events-none shadow-lg">
                 {{ cfg.label }}
                 <div class="absolute -bottom-1 left-1/2 -translate-x-1/2 w-2 h-2 bg-slate-800 rotate-45"></div>
               </div>
            </button>
            
            <div class="w-px h-6 bg-slate-200/60 mx-1"></div>
            
            <button @click="selectedSlots.clear()"
                    class="relative group flex items-center justify-center w-10 h-10 rounded-full bg-white/70 hover:bg-red-50 border border-white/50 text-slate-400 hover:text-red-500 transition-all duration-300 hover:scale-110 active:scale-95 shadow-sm">
               <X class="w-4 h-4" />
               <!-- Hover tooltip -->
               <div class="absolute bottom-full mb-3 px-3 py-1.5 bg-slate-800 text-white text-[10px] font-black uppercase tracking-widest rounded-lg opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap pointer-events-none shadow-lg">
                 Cancelar
                 <div class="absolute -bottom-1 left-1/2 -translate-x-1/2 w-2 h-2 bg-slate-800 rotate-45"></div>
               </div>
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
