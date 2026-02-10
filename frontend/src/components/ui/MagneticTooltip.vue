<script setup lang="ts">
import { useMagneticTooltip } from '@/composables/useMagneticTooltip'

const { isVisible, text, x, y } = useMagneticTooltip()
</script>

<template>
  <Teleport to="body">
    <Transition name="tooltip">
      <div 
        v-if="isVisible"
        class="fixed z-[9999] pointer-events-none bg-slate-900 text-white px-3 py-1.5 rounded-xl text-[11px] font-black uppercase tracking-widest shadow-2xl transition-transform duration-150 ease-out will-change-transform"
        :style="{ 
          left: '0px', 
          top: '0px', 
          transform: `translate3d(${x}px, ${y}px, 0)` 
        }"
      >
        {{ text }}
        <div class="absolute -top-1 left-4 w-2 h-2 bg-slate-900 rotate-45"></div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.tooltip-enter-active,
.tooltip-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.tooltip-enter-from,
.tooltip-leave-to {
  opacity: 0;
  transform: translate3d(var(--tw-translate-x), calc(var(--tw-translate-y) - 4px), 0) !important;
}
</style>
