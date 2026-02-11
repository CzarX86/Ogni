<script setup lang="ts">
import { Spinner } from '@/components/ui/spinner'

defineProps<{
  active: boolean
  userName?: string
}>()
</script>

<template>
  <Teleport to="body">
    <Transition name="overlay">
      <div 
        v-if="active" 
        class="fixed inset-0 z-[100] flex flex-col items-center justify-center bg-slate-50/80 backdrop-blur-2xl transition-all duration-700"
      >
        <div class="flex flex-col items-center gap-8 animate-in fade-in zoom-in duration-700">
          <div class="relative">
             <div class="w-24 h-24 rounded-[2.5rem] bg-slate-900 flex items-center justify-center text-white text-4xl font-bold shadow-2xl animate-pulse">
               R
             </div>
             <div class="absolute -bottom-2 -right-2">
                <div class="w-8 h-8 rounded-full bg-emerald-500 border-4 border-white flex items-center justify-center shadow-lg">
                   <div class="w-1.5 h-1.5 rounded-full bg-white animate-ping"></div>
                </div>
             </div>
          </div>
          
          <div class="text-center space-y-2">
            <h2 class="text-3xl font-black text-slate-900 tracking-tight">
              {{ userName ? `Até logo, ${userName.split(' ')[0]}` : 'Até logo' }}
            </h2>
            <p class="text-slate-500 font-medium">Saindo da sua conta com segurança...</p>
          </div>

          <div class="flex items-center gap-3 px-6 py-3 rounded-full bg-white/50 border border-slate-200 shadow-sm">
            <Spinner class="w-4 h-4 text-slate-400" />
            <span class="text-xs font-bold uppercase tracking-widest text-slate-400">Processando</span>
          </div>
        </div>

        <!-- Decorative elements -->
        <div class="absolute top-0 right-0 w-96 h-96 bg-emerald-500/5 rounded-full blur-[120px] -translate-y-1/2 translate-x-1/2"></div>
        <div class="absolute bottom-0 left-0 w-96 h-96 bg-emerald-500/5 rounded-full blur-[120px] translate-y-1/2 -translate-x-1/2"></div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.overlay-enter-active,
.overlay-leave-active {
  transition: opacity 0.5s ease;
}

.overlay-enter-from,
.overlay-leave-to {
  opacity: 0;
}
</style>
