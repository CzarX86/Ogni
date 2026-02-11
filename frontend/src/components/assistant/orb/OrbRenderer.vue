<script setup lang="ts">
import { computed } from 'vue'
import AssistantOrb from '@/components/assistant/orb/AssistantOrb.vue'
import LegacyAssistantOrb from '@/components/assistant/orb/LegacyAssistantOrb.vue'
import AssistantOrbRorschach from '@/components/assistant/orb/AssistantOrbRorschach.vue'
import type { OrbFineTuningState, OrbStateTuning, OrbVersionId, OrbVersionTuning } from '@/composables/useOrbBranding'
import { useOrbBranding } from '@/composables/useOrbBranding'

const props = withDefaults(defineProps<{
  version: OrbVersionId
  size?: number | string
  state?: string
  audioReactive?: boolean
  tuning?: OrbVersionTuning | null
  stateTuning?: Partial<Record<OrbFineTuningState, OrbStateTuning>> | null
}>(), {
  size: 64,
  state: 'idle',
  audioReactive: true,
  tuning: null,
  stateTuning: null,
})

const { tuningToStyle } = useOrbBranding()

const componentMap = {
  classic: LegacyAssistantOrb,
  premium: AssistantOrb,
  rorschach: AssistantOrbRorschach,
}

const currentComponent = computed(() => componentMap[props.version] || AssistantOrb)
const visualStyle = computed(() => (props.tuning ? tuningToStyle(props.tuning) : {}))

const componentProps = computed(() => {
  const baseProps: Record<string, any> = {
    size: props.size,
    state: props.state,
    audioReactive: props.audioReactive,
    motionSpeed: props.tuning?.motion_speed ?? 1,
    flowDirection: props.tuning?.flow_direction ?? 1,
    responseIntensity: props.tuning?.response_intensity ?? 1,
    reactionSpeed: props.tuning?.reaction_speed ?? 1,
    stateTuning: props.stateTuning,
  }

  if (props.version !== 'rorschach') {
    baseProps.variant = 'default'
  }
  return baseProps
})

const wrapperStyle = computed(() => {
  const dimension = typeof props.size === 'number' ? `${props.size}px` : props.size
  return {
    width: dimension,
    height: dimension,
  }
})
</script>

<template>
  <div class="relative flex items-center justify-center" :style="wrapperStyle">
    <div class="flex h-full w-full items-center justify-center" :style="visualStyle">
      <component :is="currentComponent" v-bind="componentProps" />
    </div>
  </div>
</template>
