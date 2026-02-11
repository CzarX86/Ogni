<script setup lang="ts">
import { ref } from 'vue'
import { 
  Activity, 
  TrendingUp, 
  Users, 
  Settings, 
  Search, 
  Bell, 
  Calendar, 
  Layers,
  MousePointer2,
  Cpu,
  Zap,
  Star
} from 'lucide-vue-next'
import { useMagneticTooltip } from '@/composables/useMagneticTooltip'

const { show, hide } = useMagneticTooltip()

const activeButtons = ref<Record<string, boolean>>({})

const toggleButton = (id: string) => {
  activeButtons.value[id] = !activeButtons.value[id]
}

const bentoItems = [
  { id: 'kpi-1', title: 'Activity', value: '84%', icon: Activity, size: 'col-span-4 row-span-2', color: 'text-emerald-600' },
  { id: 'kpi-2', title: 'Growth', value: '+12.5%', icon: TrendingUp, size: 'col-span-4 row-span-2', color: 'text-green-500' },
  { id: 'search', title: 'Search', type: 'input', size: 'col-span-4 row-span-1' },
  { id: 'notifications', title: 'Alerts', value: '3 New', icon: Bell, size: 'col-span-4 row-span-1', color: 'text-orange-500' },
  { id: 'main-chart', title: 'System Performance', type: 'chart', size: 'col-span-8 row-span-4' },
  { id: 'calendar', title: 'Schedule', icon: Calendar, size: 'col-span-4 row-span-4', type: 'calendar' },
  { id: 'users', title: 'Active Users', value: '1,284', icon: Users, size: 'col-span-4 row-span-2' },
  { id: 'settings', title: 'System Config', icon: Settings, size: 'col-span-4 row-span-2' },
]

</script>

<template>
  <div class="neumorphic-page min-h-screen p-8 md:p-12 font-sans overflow-x-hidden">
    <!-- Header -->
    <header class="flex justify-between items-center mb-12 animate-fade-in-up">
      <div>
        <h1 class="text-3xl font-black text-slate-700 tracking-tight flex items-center gap-3">
          <div class="w-12 h-12 rounded-2xl neu-intense-flat flex items-center justify-center">
            <Cpu class="w-6 h-6 text-emerald-600" />
          </div>
          Lab: Neumorphic Bento
        </h1>
        <p class="text-slate-500 mt-2 font-medium">Testing intense depth and bento arrangements.</p>
      </div>
      
      <div class="flex gap-6">
        <button 
          @mouseenter="show('Quick Settings')" 
          @mouseleave="hide"
          class="w-12 h-12 rounded-2xl neu-intense-flat flex items-center justify-center tap-bounce text-slate-600 hover:text-emerald-600 transition-colors"
        >
          <Settings class="w-6 h-6" />
        </button>
        <button 
          @mouseenter="show('Trigger Zap')" 
          @mouseleave="hide"
          class="w-12 h-12 rounded-2xl neu-intense-flat flex items-center justify-center tap-bounce text-slate-600 hover:text-yellow-500 transition-colors"
        >
          <Zap class="w-6 h-6" />
        </button>
      </div>
    </header>

    <!-- Bento Grid -->
    <div class="grid grid-cols-12 grid-rows-8 gap-8 max-w-7xl mx-auto h-[1000px]">
      <div 
        v-for="(item, index) in bentoItems" 
        :key="item.id"
        :class="[
          item.size,
          'rounded-[32px] p-8 flex flex-col transition-all duration-300 animate-fade-in-up',
          activeButtons[item.id] ? 'neu-intense-pressed scale-[0.98]' : 'neu-intense-flat hover-lift cursor-pointer'
        ]"
        :style="{ animationDelay: `${index * 50}ms` }"
        @click="toggleButton(item.id)"
        @mouseenter="show(`Interacting with ${item.title}`)"
        @mouseleave="hide"
      >
        <!-- Header -->
        <div class="flex justify-between items-start mb-4">
          <div v-if="item.icon" :class="['p-3 rounded-2xl neu-inner-flat', item.color || 'text-slate-600']">
            <component :is="item.icon" class="w-6 h-6" />
          </div>
          <div v-else class="p-3 rounded-2xl neu-inner-flat text-emerald-600">
             <Star class="w-6 h-6" />
          </div>
          <div class="w-8 h-8 rounded-full neu-inner-flat flex items-center justify-center">
            <div class="w-2 h-2 rounded-full bg-slate-200"></div>
          </div>
        </div>

        <!-- Content -->
        <div class="mt-auto">
          <h3 class="text-slate-400 text-sm font-bold uppercase tracking-widest mb-1">{{ item.title }}</h3>
          <p v-if="item.value" class="text-3xl font-black text-slate-700">{{ item.value }}</p>
          
          <div v-if="item.type === 'input'" class="mt-4">
            <div class="neu-inner-flat rounded-2xl px-4 py-3 flex items-center gap-3">
              <Search class="w-4 h-4 text-slate-400" />
              <input type="text" placeholder="Global search..." class="bg-transparent border-none outline-none text-slate-600 w-full font-medium" />
            </div>
          </div>

          <div v-if="item.type === 'chart'" class="flex-1 mt-6 flex items-end gap-2 pb-2 h-full">
            <div v-for="n in 12" :key="n" 
                 class="flex-1 rounded-full neu-intense-flat bg-emerald-100/50" 
                 :style="{ height: `${Math.random() * 60 + 20}%` }">
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Magnetic Info Toggle -->
    <div class="fixed bottom-12 right-12 flex flex-col items-end gap-4">
      <div class="neu-intense-flat rounded-3xl p-6 max-w-xs animate-subtle-float">
        <div class="flex items-center gap-3 mb-3">
          <MousePointer2 class="w-5 h-5 text-emerald-600" />
          <span class="font-black text-slate-700 uppercase text-xs tracking-tighter">Magnetic Tech</span>
        </div>
        <p class="text-slate-500 text-sm leading-relaxed">
          Hover anywhere to see the <span class="text-emerald-600 font-bold">magnetic tooltip</span> system in action.
        </p>
      </div>
      
      <button 
        @click="show('Feature Enhanced!')"
        class="group relative w-16 h-16 rounded-3xl neu-intense-flat flex items-center justify-center tap-bounce overflow-hidden"
      >
        <div class="absolute inset-0 bg-emerald-500 opacity-0 group-hover:opacity-10 transition-opacity"></div>
        <Layers class="w-8 h-8 text-slate-600 group-hover:text-emerald-600 transition-colors" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.neumorphic-page {
  background-color: #f0f0f3;
}

/* Intense Neumorphism Styles */
.neu-intense-flat {
  background: #f0f0f3;
  box-shadow: 
    10px 10px 20px #aeaec0,
    -10px -10px 20px #ffffff;
}

.neu-intense-pressed {
  background: #f0f0f3;
  box-shadow: 
    inset 6px 6px 12px #aeaec0,
    inset -6px -6px 12px #ffffff;
}

.neu-inner-flat {
  background: #f0f0f3;
  box-shadow: 
    inset 2px 2px 5px #aeaec0,
    inset -2px -2px 5px #ffffff;
}

/* Animations from style.css reinforced */
@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.animate-fade-in-up {
  animation: fadeInUp 0.6s cubic-bezier(0.23, 1, 0.32, 1) forwards;
}

@keyframes float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-10px); }
}

.animate-subtle-float {
  animation: float 4s ease-in-out infinite;
}

.tap-bounce {
  transition: transform 0.2s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}

.tap-bounce:active {
  transform: scale(0.92);
}

.hover-lift {
  transition: all 0.3s cubic-bezier(0.23, 1, 0.32, 1);
}

.hover-lift:hover {
  transform: translateY(-8px);
  box-shadow: 
    15px 15px 30px #aeaec0,
    -15px -15px 30px #ffffff;
}
</style>
