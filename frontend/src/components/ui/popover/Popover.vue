<script setup lang="ts">
import { PopoverRoot as RekaPopoverRoot, type PopoverRootEmits, type PopoverRootProps, useForwardPropsEmits } from 'reka-ui'

const props = defineProps<PopoverRootProps>()
const emits = defineEmits<PopoverRootEmits>()

const forwarded = useForwardPropsEmits(props, emits)
</script>

<template>
  <RekaPopoverRoot v-bind="forwarded">
    <slot />
  </RekaPopoverRoot>
</template>
