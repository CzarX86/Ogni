<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { api } from '@/services/api'
import { Sparkles } from 'lucide-vue-next'

const props = defineProps<{
  tenantId: string
}>()

const stats = ref({
  total_tokens: 0,
  total_cost_brl: 0,
})

const isBusy = ref(false)

const fetchStats = async () => {
  try {
    const response = await api.get(`/usage/summary`)
    stats.value = response
  } catch (error) {
    console.error('Failed to fetch AI stats:', error)
  }
}

const fetchStatus = async () => {
  try {
    const response = await api.get(`/ai/status`)
    isBusy.value = !!response?.is_busy
  } catch (error) {
    console.error('Failed to fetch AI status:', error)
  }
}

let statsInterval: ReturnType<typeof setInterval> | undefined
let statusInterval: ReturnType<typeof setInterval> | undefined

onMounted(() => {
  fetchStats()
  fetchStatus()
  statsInterval = setInterval(fetchStats, 30000)
  statusInterval = setInterval(fetchStatus, 10000)
})

onUnmounted(() => {
  if (statsInterval) clearInterval(statsInterval)
  if (statusInterval) clearInterval(statusInterval)
})
</script>

<template>
  <div class="fixed bottom-4 right-4 z-50">
    <div class="glass px-4 py-2 rounded-full flex items-center gap-3 text-[10px] font-medium text-slate-500 shadow-sm border border-slate-200/50 transition-all hover:scale-105 select-none">
      <div class="flex items-center gap-1.5 min-w-[60px]">
        <div :class="['w-1.5 h-1.5 rounded-full transition-all duration-500', isBusy ? 'bg-emerald-500 animate-pulse shadow-[0_0_8px_rgba(16,185,129,0.5)]' : 'bg-slate-300']"></div>
        <span class="text-slate-400 capitalize">{{ isBusy ? 'Processando' : 'Inativo' }}</span>
        <Sparkles v-if="isBusy" class="w-3 h-3 text-emerald-500 animate-spin-slow" />
      </div>

      <span class="w-px h-3 bg-slate-200"></span>

      <div class="flex items-center gap-2">
        <span class="opacity-70">Consumo:</span>
        <span class="font-bold text-slate-700">{{ stats.total_tokens?.toLocaleString() || 0 }} tokens</span>
        <span class="w-px h-3 bg-slate-200 mx-1"></span>
        <span class="font-bold text-emerald-700">R$ {{ stats.total_cost_brl?.toFixed(4) || '0.0000' }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.glass {
  background: rgba(255, 255, 255, 0.75);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
}

@keyframes spin-slow {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
.animate-spin-slow {
  animation: spin-slow 3s linear infinite;
}
</style>
