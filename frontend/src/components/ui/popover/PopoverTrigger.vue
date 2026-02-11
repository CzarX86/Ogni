<script setup lang="ts">
import { PopoverTrigger as RekaPopoverTrigger, type PopoverTriggerProps } from 'reka-ui'

const props = defineProps<PopoverTriggerProps>()
</script>

<template>
  <RekaPopoverTrigger v-bind="props">
    <slot />
  </RekaPopoverTrigger>
</template>
