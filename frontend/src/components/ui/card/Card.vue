<script setup lang="ts">
import type { HTMLAttributes } from "vue"
import { cn } from "@/lib/utils"

const props = defineProps<{
  class?: HTMLAttributes["class"]
}>()
</script>

<template>
  <div
    data-slot="card"
    :class="
      cn(
        'bg-card text-card-foreground flex flex-col gap-[var(--app-card-gap)] rounded-[var(--app-card-radius)] border-none py-[var(--app-card-padding-y)] transition-all duration-500 animate-fade-in-up',
        'shadow-sm hover:shadow-xl hover:-translate-y-1',
        props.class,
      )
    "
  >
    <slot />
  </div>
</template>
