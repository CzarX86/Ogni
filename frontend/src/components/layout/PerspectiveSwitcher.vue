<script setup lang="ts">
import { usePerspective, type Perspective } from '@/composables/usePerspective'
import { Shield, User, Users, ChevronUp, FileBarChart2 } from 'lucide-vue-next'
import { ref } from 'vue'

const { perspective, isActualOwner } = usePerspective()
const isOpen = ref(false)

const setPerspective = (p: Perspective) => {
  perspective.value = p
  isOpen.value = false
}

const perspectives: { id: Perspective, label: string, icon: any, color: string }[] = [
  { id: 'owner', label: 'Admin/Dono', icon: Shield, color: 'bg-slate-700' },
  { id: 'psychologist', label: 'Psicólogo', icon: User, color: 'bg-emerald-500' },
  { id: 'accountant', label: 'Contador', icon: FileBarChart2, color: 'bg-blue-600' },
  { id: 'patient', label: 'Paciente', icon: Users, color: 'bg-emerald-300' }
]
</script>

<template>
  <div v-if="isActualOwner" class="fixed bottom-6 left-1/2 -translate-x-1/2 z-[300]">
    <div class="relative flex flex-col items-center">
      <!-- Options Menu -->
      <transition 
        enter-active-class="transition duration-300 ease-out"
        enter-from-class="translate-y-4 opacity-0 scale-95"
        enter-to-class="translate-y-0 opacity-100 scale-100"
        leave-active-class="transition duration-200 ease-in"
        leave-from-class="translate-y-0 opacity-100 scale-100"
        leave-to-class="translate-y-4 opacity-0 scale-95"
      >
        <div v-if="isOpen" class="mb-3 bg-slate-900/90 backdrop-blur-xl border border-white/10 rounded-3xl p-2 shadow-2xl flex gap-1 min-w-[300px]">
          <button 
            v-for="p in perspectives" 
            :key="p.id"
            @click="setPerspective(p.id)"
            :class="[
              'flex-1 flex flex-col items-center gap-1.5 p-3 rounded-2xl transition-all duration-300 group',
              perspective === p.id ? 'bg-white/10 text-white' : 'text-white/40 hover:text-white/70 hover:bg-white/5'
            ]"
          >
            <div :class="['p-2 rounded-xl transition-transform group-hover:scale-110', p.id === perspective ? p.color : 'bg-white/5']">
              <component :is="p.icon" class="w-4 h-4" />
            </div>
            <span class="text-[9px] font-black uppercase tracking-widest">{{ p.label }}</span>
          </button>
        </div>
      </transition>

      <!-- Main Toggle Button -->
      <button 
        @click="isOpen = !isOpen"
        :class="[
          'h-12 px-6 rounded-full border border-white/10 backdrop-blur-xl transition-all duration-500 flex items-center gap-3 shadow-2xl group overflow-hidden',
          isOpen ? 'bg-slate-900/80 scale-105' : 'bg-slate-900/40 hover:bg-slate-900/60'
        ]"
      >
        <div class="absolute inset-0 bg-gradient-to-r from-slate-700/20 via-emerald-500/20 to-emerald-300/20 opacity-0 group-hover:opacity-100 transition-opacity duration-1000"></div>
        
        <div class="flex items-center gap-2 relative z-10">
          <div class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></div>
          <span class="text-xs font-bold text-white/90 uppercase tracking-widest">Atalhos de Visão</span>
        </div>
        
        <ChevronUp :class="['w-4 h-4 text-white/40 transition-transform duration-500', isOpen ? 'rotate-180' : '']" />
      </button>
    </div>
  </div>
</template>
