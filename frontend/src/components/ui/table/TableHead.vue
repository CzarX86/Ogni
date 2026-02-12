<script setup lang="ts">
import type { HTMLAttributes } from "vue"
import { cn } from "@/lib/utils"

const props = defineProps<{ class?: HTMLAttributes["class"] }>()
</script>

<template>
  <th
    data-slot="table-head"
    :class="cn('h-9 px-2.5 text-left align-middle text-[10px] font-semibold uppercase tracking-[0.08em] text-slate-500', props.class)"
  >
    <slot />
  </th>
</template>
