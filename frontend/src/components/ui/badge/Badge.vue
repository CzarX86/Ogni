<script setup lang="ts">
const props = defineProps<{
  variant?: 'default' | 'destructive' | 'outline' | 'secondary'
  class?: string
}>()

const getVariantClass = () => {
  switch (props.variant) {
    case 'destructive': return 'bg-red-500 text-white hover:bg-red-600'
    case 'outline': return 'border border-slate-200 text-slate-900 bg-transparent'
    case 'secondary': return 'bg-slate-100 text-slate-900 hover:bg-slate-200'
    default: return 'bg-slate-900 text-white hover:bg-slate-800'
  }
}
</script>

<template>
  <div :class="['inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2', getVariantClass(), props.class]">
    <slot />
  </div>
</template>
