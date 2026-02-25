<script setup lang="ts">
import type { HTMLAttributes } from "vue"
import { cn } from "@/lib/utils"

const props = defineProps<{
  class?: HTMLAttributes["class"]
}>()
</script>

<template>
  <div
    data-slot="card-footer"
    :class="cn('flex items-center px-[var(--app-card-padding-x)] [.border-t]:pt-[var(--app-card-border-pad)]', props.class)"
  >
    <slot />
  </div>
</template>
