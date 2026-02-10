<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import AssistantOrb from '@/components/assistant/orb/AssistantOrb.vue'

defineProps<{
  active: boolean
}>()

const emit = defineEmits(['dismiss'])

function handleKeyDown() {
    // Dismiss on any key press
    emit('dismiss')
}

onMounted(() => {
    window.addEventListener('keydown', handleKeyDown)
})

onUnmounted(() => {
    window.removeEventListener('keydown', handleKeyDown)
})
</script>

<template>
  <Transition name="fade">
    <div 
      v-if="active" 
      class="fixed inset-0 z-[9999] bg-slate-950 flex items-center justify-center cursor-default"
    >
      <!-- Background Depth -->
      <div class="absolute inset-0 bg-gradient-to-b from-slate-900 via-slate-950 to-black opacity-80"></div>
      
      <!-- Vignette -->
      <div class="absolute inset-0 shadow-[inset_0_0_200px_rgba(0,0,0,1)] pointer-events-none"></div>

      <!-- Large Center Orb -->
      <div class="relative z-10 flex flex-col items-center gap-12">
        <AssistantOrb 
          :size="320" 
          state="idle" 
          :audio-reactive="true" 
          class="drop-shadow-[0_0_50px_rgba(255,255,255,0.05)]"
        />
        
        <div class="text-center animate-pulse duration-[3000ms]">
            <p class="text-slate-500 text-sm font-light tracking-widest uppercase">Sistema em espera</p>
            <p class="text-slate-700 text-[10px] mt-2 italic">Pressione qualquer tecla para retornar</p>
        </div>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 1.5s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
