<script setup lang="ts">
import { ref, computed } from 'vue'
import { Zap, Lock, Unlock, X, Check, Copy, Layers, GripVertical } from 'lucide-vue-next'
import { Button } from '@/components/ui/button'

const props = withDefaults(defineProps<{
  startHour?: number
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

const stateConfig: Record<StateType, { label: string, color: string, icon: any, barColor: string }> = {
  [STATES.FREE]: {
    label: 'Livre',
    color: 'from-emerald-400 to-emerald-600',
    icon: Zap,
    barColor: 'bg-emerald-500'
  },
  [STATES.BLOCKED]: {
    label: 'Bloqueado',
    color: 'from-slate-400 to-slate-600',
    icon: Lock,
    barColor: 'bg-slate-500'
  },
  [STATES.FLEXIBLE]: {
    label: 'Flexível',
    color: 'from-amber-400 to-amber-600',
    icon: Unlock,
    barColor: 'bg-amber-500'
  },
  [STATES.INACTIVE]: {
    label: 'Inativo',
    color: 'transparent',
    icon: X,
    barColor: 'bg-slate-200'
  }
}

const daysLabels = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']
const fullDays = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo']

const workingHours = computed(() => {
  const hours = []
  for (let h = props.startHour; h <= props.endHour; h++) {
    hours.push(h)
  }
  return hours
})

const activeDay = ref(0)
const selectedSlots = ref<Set<string>>(new Set())
const rangeMode = ref(false)
const rangeStart = ref<{ d: number, h: number } | null>(null)
const showCopyMenu = ref(false)
const copySourceDay = ref(0)

const getSlotState = (d: number, h: number): StateType => {
  return (model.value[d.toString()]?.[h.toString()] as StateType) || STATES.INACTIVE
}

const isSelected = (d: number, h: number): boolean => {
  return selectedSlots.value.has(`${d}-${h}`)
}

const toggleSlot = (d: number, h: number) => {
  const key = `${d}-${h}`

  if (rangeMode.value) {
    if (!rangeStart.value) {
      rangeStart.value = { d, h }
      selectedSlots.value.add(key)
    } else {
      const start = rangeStart.value
      const dMin = Math.min(start.d, d)
      const dMax = Math.max(start.d, d)
      const hMin = Math.min(start.h, h)
      const hMax = Math.max(start.h, h)

      for (let dd = dMin; dd <= dMax; dd++) {
        for (let hh = hMin; hh <= hMax; hh++) {
          selectedSlots.value.add(`${dd}-${hh}`)
        }
      }
      rangeStart.value = null
      rangeMode.value = false
      try { navigator.vibrate?.(20) } catch {}
    }
    return
  }

  if (selectedSlots.value.has(key)) {
    selectedSlots.value.delete(key)
  } else {
    selectedSlots.value.add(key)
  }
  try { navigator.vibrate?.(10) } catch {}
}

const clearSelection = () => {
  selectedSlots.value.clear()
  rangeMode.value = false
  rangeStart.value = null
}

const applyState = (state: StateType) => {
  const newModel: Record<string, Record<string, StateType>> = {}
  Object.keys(model.value).forEach(d => {
    newModel[d] = { ...model.value[d] }
  })

  selectedSlots.value.forEach(key => {
    const [d, h] = key.split('-')
    if (d === undefined || h === undefined) return
    if (!newModel[d]) newModel[d] = {}
    newModel[d][h] = state
  })

  model.value = newModel
  clearSelection()
}

const copyFromDay = () => {
  const source = model.value[copySourceDay.value.toString()] || {}
  const newModel: Record<string, Record<string, StateType>> = {}
  Object.keys(model.value).forEach(d => {
    newModel[d] = { ...model.value[d] }
  })
  if (!newModel[activeDay.value]) newModel[activeDay.value] = {}
  newModel[activeDay.value] = { ...source }
  model.value = newModel
  showCopyMenu.value = false
}

const applyToAllDays = () => {
  const source = model.value[activeDay.value.toString()] || {}
  const newModel: Record<string, Record<string, StateType>> = {}
  for (let d = 0; d < 7; d++) {
    newModel[d] = { ...source }
  }
  model.value = newModel
}

const selectedCount = computed(() => selectedSlots.value.size)

const stateSequence: StateType[] = [STATES.FREE, STATES.BLOCKED, STATES.FLEXIBLE, STATES.INACTIVE]

const cycleState = (d: number, h: number) => {
  const current = getSlotState(d, h)
  const idx = stateSequence.indexOf(current)
  const next = stateSequence[(idx + 1) % stateSequence.length]
  const newModel: Record<string, Record<string, StateType>> = {}
  Object.keys(model.value).forEach(dd => {
    newModel[dd] = { ...model.value[dd] }
  })
  if (!newModel[d]) newModel[d] = {}
  newModel[d][h] = next
  model.value = newModel
  try { navigator.vibrate?.(8) } catch {}
}
</script>

<template>
  <div class="flex flex-col gap-3 w-full mt-2">
    <!-- Day Tabs -->
    <div class="flex items-center gap-1 overflow-x-auto no-scrollbar -mx-1 px-1">
      <button
        v-for="(label, d) in daysLabels"
        :key="label"
        @click="activeDay = d"
        :class="[
          'flex-shrink-0 px-4 py-2.5 rounded-[1.25rem] text-[11px] font-black uppercase tracking-widest transition-all duration-300 active:scale-95',
          activeDay === d
            ? 'bg-slate-800 text-white shadow-lg shadow-slate-800/20'
            : 'bg-white/70 text-slate-600 border border-white/40'
        ]"
      >
        {{ label }}
      </button>
    </div>

    <!-- Day label + Quick Actions -->
    <div class="flex items-center justify-between">
      <span class="text-sm font-black text-slate-800">{{ fullDays[activeDay] }}</span>
      <div class="flex items-center gap-1.5">
        <!-- Copy from day -->
        <div class="relative">
          <button
            @click="showCopyMenu = !showCopyMenu; rangeMode = false"
            class="flex items-center gap-1 px-2.5 py-1.5 rounded-[1.25rem] text-[10px] font-black text-slate-500 uppercase tracking-tight bg-white/60 border border-white/40 active:scale-95 transition-all"
          >
            <Copy class="w-3 h-3" />
            Copiar
          </button>
          <div v-if="showCopyMenu" class="absolute top-full mt-1 right-0 z-50 glass rounded-[1.25rem] p-2 shadow-xl border border-white/40 min-w-[160px] animate-in fade-in zoom-in-95">
            <p class="text-[9px] font-black text-slate-400 uppercase tracking-tight px-2 py-1">Copiar de</p>
            <button
              v-for="(label, d) in daysLabels"
              :key="'copy-'+d"
              @click="copySourceDay = d; copyFromDay()"
              :disabled="d === activeDay"
              :class="[
                'w-full text-left px-3 py-2 rounded-xl text-[11px] font-bold transition-all',
                d === activeDay ? 'text-slate-300' : 'text-slate-700 hover:bg-white/60 active:scale-95'
              ]"
            >
              {{ fullDays[d] }}
            </button>
          </div>
        </div>

        <!-- Apply to all -->
        <button
          @click="applyToAllDays"
          class="flex items-center gap-1 px-2.5 py-1.5 rounded-[1.25rem] text-[10px] font-black text-slate-500 uppercase tracking-tight bg-white/60 border border-white/40 active:scale-95 transition-all"
        >
          <Layers class="w-3 h-3" />
          Todos
        </button>

        <!-- Range mode toggle -->
        <button
          @click="rangeMode = !rangeMode; rangeStart = null; selectedSlots.clear()"
          :class="[
            'flex items-center gap-1 px-2.5 py-1.5 rounded-[1.25rem] text-[10px] font-black uppercase tracking-tight transition-all active:scale-95',
            rangeMode
              ? 'bg-amber-100 text-amber-700 border border-amber-300'
              : 'bg-white/60 text-slate-500 border border-white/40'
          ]"
        >
          <GripVertical class="w-3 h-3" />
          Faixa
          <span v-if="rangeStart" class="text-[8px] ml-0.5">●</span>
        </button>
      </div>
    </div>

    <!-- Range mode hint -->
    <div v-if="rangeMode" class="px-3 py-2 rounded-[1.25rem] bg-amber-50/80 border border-amber-200 text-[10px] font-bold text-amber-700 text-center animate-in fade-in zoom-in-95">
      {{ rangeStart ? 'Toque no horário final da faixa' : 'Toque no primeiro horário da faixa' }}
    </div>

    <!-- Hour List -->
    <div class="flex flex-col gap-1 max-h-[50vh] overflow-y-auto rounded-[1.25rem] bg-white/10 border border-white/20 p-2">
      <div
        v-for="h in workingHours"
        :key="h"
        @click="toggleSlot(activeDay, h)"
        @dblclick="cycleState(activeDay, h)"
        class="flex items-center gap-3 px-3 py-2.5 rounded-xl cursor-pointer transition-all duration-200 active:scale-[0.98] group"
        :class="[
          isSelected(activeDay, h)
            ? 'bg-slate-800/10 ring-2 ring-slate-800/30'
            : 'hover:bg-white/40'
        ]"
      >
        <!-- Hour label -->
        <span class="text-[11px] font-black text-slate-500 tabular-nums w-10 text-right">
          {{ h.toString().padStart(2, '0') }}:00
        </span>

        <!-- State bar -->
        <div class="flex-1 h-7 rounded-lg overflow-hidden flex items-center relative">
          <div
            :class="[
              'h-full rounded-lg transition-all duration-300',
              getSlotState(activeDay, h) === STATES.INACTIVE
                ? 'bg-slate-100 border border-dashed border-slate-300 w-full'
                : stateConfig[getSlotState(activeDay, h)].barColor + ' w-full'
            ]"
          ></div>
          <!-- State label overlay -->
          <span
            :class="[
              'absolute inset-0 flex items-center px-3 text-[10px] font-black uppercase tracking-tight',
              getSlotState(activeDay, h) === STATES.INACTIVE
                ? 'text-slate-400'
                : 'text-white/90'
            ]"
          >
            {{ stateConfig[getSlotState(activeDay, h)].label }}
            <span class="text-white/50 ml-1 text-[8px]">(toque duplo p/ trocar)</span>
          </span>
        </div>

        <!-- Selection check -->
        <div
          :class="[
            'w-5 h-5 rounded-full border-2 flex items-center justify-center transition-all duration-200',
            isSelected(activeDay, h)
              ? 'bg-slate-800 border-slate-800 scale-100'
              : 'border-slate-300 scale-75 group-hover:scale-100'
          ]"
        >
          <Check v-if="isSelected(activeDay, h)" class="w-3 h-3 text-white" />
        </div>
      </div>
    </div>

    <!-- Selection summary between list and bottom bar -->
    <div v-if="selectedCount > 0 && !rangeMode" class="text-center">
      <span class="text-[10px] font-black text-slate-500 uppercase tracking-tight">
        {{ selectedCount }} {{ selectedCount === 1 ? 'slot selecionado' : 'slots selecionados' }}
      </span>
    </div>

    <!-- Bottom Action Bar -->
    <Teleport to="body">
      <div
        v-if="selectedCount > 0 && !rangeMode"
        class="fixed z-[10000] bottom-0 left-0 right-0 animate-in fade-in slide-in-from-bottom-4 duration-300"
      >
        <div class="mx-3 mb-3 p-2.5 glass rounded-[1.5rem] shadow-2xl border border-white/50">
          <div class="flex items-center gap-2">
            <!-- State buttons -->
            <div class="flex items-center gap-1.5 flex-1 justify-center">
              <button
                v-for="(cfg, state) in stateConfig"
                :key="'mobile-' + state"
                @click="applyState(state as StateType)"
                :class="[
                  'flex items-center gap-1.5 px-3 py-2.5 rounded-xl transition-all active:scale-95',
                  state === STATES.INACTIVE
                    ? 'bg-slate-100 text-slate-500'
                    : 'bg-gradient-to-br ' + cfg.color + ' text-white shadow-md'
                ]"
              >
                <component :is="cfg.icon" class="w-4 h-4" />
                <span class="text-[10px] font-black uppercase tracking-tight">{{ cfg.label }}</span>
              </button>
            </div>

            <div class="h-8 w-px bg-slate-200/50"></div>

            <!-- Cancel -->
            <button
              @click="clearSelection"
              class="p-2.5 rounded-xl hover:bg-red-50 text-slate-400 hover:text-red-500 transition-all active:scale-90 flex-shrink-0"
            >
              <X class="w-5 h-5" />
            </button>
          </div>
        </div>
      </div>
    </Teleport>

    <!-- Close overlay when tapping outside copy menu -->
    <div v-if="showCopyMenu" class="fixed inset-0 z-40" @click="showCopyMenu = false"></div>
  </div>
</template>

<style scoped>
.glass { background: rgba(255, 255, 255, 0.75); backdrop-filter: blur(12px) saturate(180%); }
.no-scrollbar::-webkit-scrollbar { display: none; }
.no-scrollbar { -ms-overflow-style: none; scrollbar-width: none; }
</style>
