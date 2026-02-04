<!-- @fallthroughAttributes true -->
<!-- @strictTemplates true -->

<script setup lang="ts">
import type { HTMLAttributes } from "vue"
import { cn } from "@/lib/utils"

const props = defineProps<{ class?: HTMLAttributes["class"] }>()
</script>

<template>
  <optgroup v-bind="props" :class="cn('px-2 py-1.5 text-sm font-semibold', props.class)">
    <slot />
  </optgroup>
</template>
