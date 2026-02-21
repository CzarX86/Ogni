<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed, watch } from 'vue'
import { InkblotRenderer, type InkblotParams } from '@/components/assistant/orb/inkblotRenderer'
import { useAudioReactive, type AudioSourceType as ReactiveAudioSourceType } from '@/composables/useAudioReactive'
import type { AssistantState } from '@/components/assistant/orb/AssistantOrb.vue'
import type { OrbFineTuningState, OrbStateTuning } from '@/composables/useOrbBranding'

import fabricTexture from '@/assets/rorschach_fabric_v2.png'

export type AudioSourceProp = ReactiveAudioSourceType | 'auto'
type OrbPerformanceMode = 'auto' | 'high' | 'low'

const props = withDefaults(defineProps<{
  state?: AssistantState
  size?: number | string
  audioReactive?: boolean
  audioSource?: AudioSourceProp
  seed?: number
  motionSpeed?: number
  flowDirection?: number
  responseIntensity?: number
  reactionSpeed?: number
  stateTuning?: Partial<Record<OrbFineTuningState, OrbStateTuning>> | null
  performanceMode?: OrbPerformanceMode
}>(), {
  state: 'idle',
  size: 64,
  audioReactive: true,
  audioSource: 'auto',
  seed: 42, // Rorschach seed
  motionSpeed: 1,
  flowDirection: 1,
  responseIntensity: 1,
  reactionSpeed: 1,
  stateTuning: null,
  performanceMode: 'auto',
})

const emit = defineEmits<{
  (e: 'onMicPermissionNeeded'): void
  (e: 'onAudioError', err: string): void
  (e: 'onReady'): void
}>()

// --- Refs & State ---
const rootEl = ref<HTMLElement | null>(null)
const canvasRef = ref<HTMLCanvasElement | null>(null)
const renderer = ref<InkblotRenderer | null>(null)
const animationFrameId = ref<number | null>(null)

const { isListening, metrics, startListening, stopListening } = useAudioReactive()

const isHovered = ref(false)
const sphereScale = ref(1.0)
const pulseTime = ref(0)
const mousePos = ref({ x: 0.5, y: 0.5 })
const lowPowerMode = ref(false)

const LOW_POWER_STORAGE_KEY = 'ps_orb_low_power'

const readStoredLowPower = () => {
  try {
    return window.localStorage.getItem(LOW_POWER_STORAGE_KEY) === '1'
  } catch {
    return false
  }
}

const writeStoredLowPower = (value: boolean) => {
  try {
    window.localStorage.setItem(LOW_POWER_STORAGE_KEY, value ? '1' : '0')
  } catch {
    // Ignore storage failures (private mode, disabled storage, etc.)
  }
}

const computeHeuristicLowPower = () => {
  const prefersReducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches ?? false
  const cores = Number(navigator.hardwareConcurrency || 0)
  const mem = Number((navigator as any).deviceMemory || 0)
  const lowCores = cores > 0 && cores <= 4
  const lowMem = mem > 0 && mem <= 4
  return prefersReducedMotion || lowCores || lowMem
}

const getResolutionScale = () => (lowPowerMode.value ? 0.72 : 0.9)
const getDprCap = () => (lowPowerMode.value ? 1.2 : 1.8)
const getShaderQuality = () => (lowPowerMode.value ? 0.48 : 0.9)

// Configurações específicas para o visual Rorschach
const stateConfig = {
  idle:      { speed: 0.02, warp: 0.45, threshold: 0.56, color: [0.03, 0.03, 0.03] as [number, number, number], radialSpeed: 0.0 },
  listening: { speed: 0.12, warp: 0.75, threshold: 0.52, color: [0, 0, 0] as [number, number, number], radialSpeed: 0.5 },
  thinking:  { speed: 0.15, warp: 0.95, threshold: 0.58, color: [0.1, 0.1, 0.1] as [number, number, number], radialSpeed: 0.2 },
  analyzing: { speed: 0.08, warp: 1.10, threshold: 0.62, color: [0.05, 0.02, 0.08] as [number, number, number], radialSpeed: 1.0 },
  speaking:  { speed: -0.14, warp: 0.85, threshold: 0.53, color: [0, 0, 0] as [number, number, number], radialSpeed: 0.8 }, 
  success:   { speed: 0.05, warp: 0.40, threshold: 0.50, color: [0, 0.1, 0] as [number, number, number], radialSpeed: 0.0 }, 
  error:     { speed: 0.20, warp: 1.20, threshold: 0.60, color: [0.2, 0, 0] as [number, number, number], radialSpeed: 2.0 },
  alert:     { speed: 0.10, warp: 0.70, threshold: 0.50, color: [0, 0.15, 0.1] as [number, number, number], radialSpeed: 0.3 },
}

const configurableStates = new Set<OrbFineTuningState>(['idle', 'listening', 'thinking', 'speaking', 'success', 'error'])

const hexToRgbUnit = (hexColor: string): [number, number, number] => {
  const normalized = String(hexColor || '').trim()
  if (!/^#[0-9a-fA-F]{6}$/.test(normalized)) return [0, 0, 0]
  const red = parseInt(normalized.slice(1, 3), 16) / 255
  const green = parseInt(normalized.slice(3, 5), 16) / 255
  const blue = parseInt(normalized.slice(5, 7), 16) / 255
  return [red, green, blue]
}

const currentParams = ref<InkblotParams>({
  time: 0,
  speed: 0.03,
  scale: 1.4,
  warpStrength: 0.50,
  warpScale: 1.5,
  threshold: 0.55,
  edgeSoftness: 0.08,
  invert: false,
  seed: props.seed,
  aspectRatio: 1.0,
  color: [...stateConfig.idle.color],
  symmetry: true, // Rorschach é sempre simétrico
  radialSpeed: 0.0,
  focusCount: 1,
  focusPointA: [0.5, 0.5],
  focusPointB: [0.5, 0.5],
  focusStrength: 1,
  quality: 0.9,
})

// --- Lifecycle ---
let resizeObserver: ResizeObserver | null = null

onMounted(() => {
  if (props.performanceMode === 'low') {
    lowPowerMode.value = true
  } else if (props.performanceMode === 'high') {
    lowPowerMode.value = false
  } else {
    lowPowerMode.value = readStoredLowPower() || computeHeuristicLowPower()
  }

  if (canvasRef.value) {
    renderer.value = new InkblotRenderer(canvasRef.value)
    if (rootEl.value) {
        resizeObserver = new ResizeObserver(() => handleResize())
        resizeObserver.observe(rootEl.value)
    }
    handleResize()
    startRenderLoop()
    emit('onReady')
  }
  handleAudioState()
})

onUnmounted(() => {
  if (animationFrameId.value) cancelAnimationFrame(animationFrameId.value)
  if (resizeObserver) resizeObserver.disconnect()
  renderer.value?.dispose()
  stopListening()
})

watch(() => props.state, handleAudioState)
watch(() => props.audioReactive, handleAudioState)
watch(() => props.audioSource, handleAudioState)

// --- Logic ---
function handleAudioState() {
  const needsMic = props.audioReactive && props.audioSource === 'mic' && props.state === 'listening'
  
  if (needsMic && !isListening.value) {
      startListening().catch(() => emit('onMicPermissionNeeded'))
  } else if (!needsMic && isListening.value) {
      stopListening()
  }
}

function handleResize() {
  if (!canvasRef.value || !rootEl.value) return
  const dpr = Math.min(window.devicePixelRatio || 1, getDprCap())
  const resolutionScale = getResolutionScale()
  const width = rootEl.value.clientWidth || 64
  const height = rootEl.value.clientHeight || 64
  canvasRef.value.width = Math.max(64, Math.round(width * dpr * resolutionScale))
  canvasRef.value.height = Math.max(64, Math.round(height * dpr * resolutionScale))
  currentParams.value.aspectRatio = width / height
}

function startRenderLoop() {
  let previousTime = performance.now()
  let lastFrameTime = 0
  let sampledFrames = 0
  let slowFrames = 0
  let qualityLocked = lowPowerMode.value

  const loop = (timestamp: number) => {
    if (document.hidden) {
      animationFrameId.value = requestAnimationFrame(loop)
      return
    }
    const frameInterval = lowPowerMode.value ? (1000 / 20) : (1000 / 30)
    if (timestamp - lastFrameTime < frameInterval) {
      animationFrameId.value = requestAnimationFrame(loop)
      return
    }

    if (!qualityLocked && lastFrameTime > 0) {
      const frameMs = timestamp - lastFrameTime
      sampledFrames += 1
      if (frameMs > 55) slowFrames += 1
      if (sampledFrames >= 45) {
        if (slowFrames >= 10) {
          lowPowerMode.value = true
          writeStoredLowPower(true)
          handleResize()
        }
        qualityLocked = true
      }
    }

    lastFrameTime = timestamp
    const dt = Math.min(0.1, (timestamp - previousTime) / 1000)
    previousTime = timestamp
    updatePhysics(dt)
    if (renderer.value) {
      renderer.value.render(currentParams.value)
    }
    animationFrameId.value = requestAnimationFrame(loop)
  }
  animationFrameId.value = requestAnimationFrame(loop)
}

function updatePhysics(dt: number) {
  const baseTarget = (stateConfig as Record<string, any>)[props.state] || stateConfig.idle
  const lerp = (a: number, b: number, t: number) => a + (b - a) * t
  const editableState = configurableStates.has(props.state as OrbFineTuningState)
    ? (props.state as OrbFineTuningState)
    : null
  const stateOverride = editableState ? props.stateTuning?.[editableState] : null
  const stateColor = stateOverride ? hexToRgbUnit(stateOverride.color_hex) : baseTarget.color
  const stateFocusPoints = stateOverride?.focus_points?.length ? stateOverride.focus_points : [{ x: 0.5, y: 0.5 }]
  const primaryFocus = stateFocusPoints[0] || { x: 0.5, y: 0.5 }
  const secondaryFocus = stateFocusPoints[1] || primaryFocus

  const stateMotionSpeed = stateOverride?.motion_speed ?? Math.abs(baseTarget.speed)
  const stateFlowDirection = stateOverride?.flow_direction ?? (baseTarget.speed >= 0 ? 1 : -1)
  const stateResponseIntensity = stateOverride?.response_intensity ?? 1
  const stateReactionSpeed = stateOverride?.reaction_speed ?? 1
  const stateRadialSpeed = stateOverride?.radial_speed ?? baseTarget.radialSpeed
  const targetWarpBase = stateOverride?.warp ?? baseTarget.warp
  const targetThresholdBase = stateOverride?.threshold ?? baseTarget.threshold

  const motionSpeed = Math.max(0.2, props.motionSpeed)
  const responseIntensity = props.responseIntensity * stateResponseIntensity
  const reactionSpeed = Math.max(0.4, props.reactionSpeed * stateReactionSpeed)
  const flowDirection = props.flowDirection * stateFlowDirection

  // Pulse Logic (Vitality)
  pulseTime.value += dt
  const pulseScale = props.state === 'idle' ? 1.0 + Math.sin(pulseTime.value * 1.5) * 0.02 : 1.0

  // Audio Modifiers
  let audioWarpMod = 0
  let audioSpeedMod = 0
  if (props.audioReactive && (isListening.value || props.state === 'speaking')) {
     const m = metrics.value
     audioWarpMod = ((m.bass * 0.5) + (m.onset * 0.4)) * responseIntensity
     audioSpeedMod = (m.mid * 0.5) * responseIntensity
  }

  const smoothFactor = Math.max(0.5, 4.0 * dt * reactionSpeed)
  const actualSpeed = ((stateMotionSpeed * motionSpeed) + audioSpeedMod) * flowDirection
  currentParams.value.time += actualSpeed * dt
  
  // Magnetic effect: shift seed slightly based on mouse pos
  const targetSeed = props.seed + (mousePos.value.x * 0.1 * responseIntensity) + (mousePos.value.y * 0.1 * responseIntensity)
  currentParams.value.seed = lerp(currentParams.value.seed || props.seed, targetSeed, smoothFactor)

  currentParams.value.speed = lerp(currentParams.value.speed, actualSpeed, smoothFactor)
  currentParams.value.warpStrength = lerp(currentParams.value.warpStrength, targetWarpBase + audioWarpMod, smoothFactor)
  currentParams.value.threshold = lerp(currentParams.value.threshold, targetThresholdBase, smoothFactor)
  currentParams.value.radialSpeed = lerp(
    currentParams.value.radialSpeed || 0.0,
    stateRadialSpeed * motionSpeed * flowDirection,
    smoothFactor,
  )
  const softnessBoost = lowPowerMode.value ? 0.05 : 0
  currentParams.value.edgeSoftness = lerp(
    currentParams.value.edgeSoftness,
    (stateOverride?.edge_softness ?? 0.08) + softnessBoost,
    smoothFactor,
  )
  currentParams.value.focusCount = stateFocusPoints.length > 1 ? 2 : 1
  currentParams.value.focusPointA = [primaryFocus.x, primaryFocus.y]
  currentParams.value.focusPointB = [secondaryFocus.x, secondaryFocus.y]
  currentParams.value.focusStrength = responseIntensity
  
  // Interpolate Color
  currentParams.value.color[0] = lerp(currentParams.value.color[0], stateColor[0], smoothFactor)
  currentParams.value.color[1] = lerp(currentParams.value.color[1], stateColor[1], smoothFactor)
  currentParams.value.color[2] = lerp(currentParams.value.color[2], stateColor[2], smoothFactor)

  const targetScale = (isHovered.value ? 1.0 + (0.1 * responseIntensity) : 1.0) * pulseScale
  sphereScale.value = lerp(sphereScale.value, targetScale, smoothFactor * 2)
  currentParams.value.quality = getShaderQuality()
}

function handleMouseMove(e: MouseEvent) {
  if (!rootEl.value) return
  const rect = rootEl.value.getBoundingClientRect()
  mousePos.value = {
    x: (e.clientX - rect.left) / rect.width,
    y: (e.clientY - rect.top) / rect.height
  }
}

const wrapperStyle = computed(() => {
    const s = typeof props.size === 'number' ? `${props.size}px` : props.size
    return { width: s, height: s }
})

const innerStyle = computed(() => ({
    transform: `scale(${sphereScale.value})`
}))
</script>

<template>
  <div 
    ref="rootEl"
    class="rorschach-orb relative z-[10] rounded-full select-none cursor-pointer group transition-transform duration-500 ease-out"
    :style="wrapperStyle"
    @mouseenter="isHovered = true"
    @mouseleave="isHovered = false"
    @mousemove="handleMouseMove"
  >
    <div class="w-full h-full rounded-full overflow-hidden relative shadow-2xl border-4 border-slate-900/10" :style="innerStyle">
      <!-- 1. Camada de Tecido (Base) -->
      <div 
        class="absolute inset-0 bg-cover bg-center bg-no-repeat brightness-110 contrast-125 saturate-50"
        :style="{ backgroundImage: `url(${fabricTexture})` }"
      ></div>
      
      <!-- 2. Overlay de Fibras (Multiplicado) -->
      <div class="absolute inset-0 bg-slate-900/5 mix-blend-multiply pointer-events-none"></div>

      <!-- 3. Camada do Shader (As Manchas) -->
      <!-- Usamos mix-blend-multiply para que a mancha pareça absorvida pelo tecido -->
      <div class="absolute inset-0 mask-layer">
          <canvas 
            ref="canvasRef" 
            class="w-full h-full mix-blend-multiply opacity-90 transition-opacity duration-700"
          ></canvas>
      </div>

      <!-- 4. Sombras e Volume (Profundidade do Orbe Panos) -->
      <div class="absolute inset-0 rounded-full pointer-events-none overflow-hidden">
          <!-- Sombra interna para dar volume esférico -->
          <div class="absolute inset-0 shadow-[inset_0_4px_20px_rgba(0,0,0,0.6),inset_0_-2px_10px_rgba(255,255,255,0.2)]"></div>
          
          <!-- Brilho suave no topo para sugerir luz batendo no pano -->
          <div class="absolute top-0 left-1/4 w-1/2 h-1/3 bg-white/10 blur-2xl rounded-full"></div>
          
          <!-- O "desgaste" extra nas bordas -->
          <div class="absolute inset-0 border-[10px] border-black/10 blur-md rounded-full"></div>
      </div>
    </div>

    <!-- Status Badge (Vintage style) -->
    <div v-if="props.state === 'listening'" class="absolute -bottom-2 -right-2">
        <div class="w-6 h-6 rounded-full bg-red-700 border-2 border-slate-900 shadow-lg animate-pulse"></div>
    </div>
  </div>
</template>

<style scoped>
.rorschach-orb {
    filter: drop-shadow(0 10px 20px rgba(0,0,0,0.4));
}
.mask-layer {
    /* Máscara radial para garantir que as manchas não vazem das bordas e tenham um degradê suave */
    mask-image: radial-gradient(circle at center, black 65%, transparent 100%);
    -webkit-mask-image: -webkit-radial-gradient(circle at center, black 65%, transparent 100%);
}
</style>
