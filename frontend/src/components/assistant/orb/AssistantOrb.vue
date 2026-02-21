<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, computed } from 'vue'
import { InkblotRenderer, type InkblotParams } from '@/components/assistant/orb/inkblotRenderer'
import { useAudioReactive, type AudioSourceType as ReactiveAudioSourceType } from '@/composables/useAudioReactive'
import { useUIPreferences } from '@/composables/useUIPreferences'
import type { OrbFineTuningState, OrbStateTuning } from '@/composables/useOrbBranding'

export type AssistantState = 'idle' | 'listening' | 'thinking' | 'speaking' | 'success' | 'error' | 'disabled' | 'analyzing' | 'alert'
export type AudioSourceProp = ReactiveAudioSourceType | 'auto'
type OrbPerformanceMode = 'auto' | 'high' | 'low'

const props = withDefaults(defineProps<{
  state?: AssistantState
  size?: number | string
  audioReactive?: boolean
  audioSource?: AudioSourceProp
  theme?: 'light' | 'dark' | 'auto'
  seed?: number
  variant?: 'default' | 'logo'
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
  theme: 'auto',
  seed: 0,
  variant: 'default',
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

const { preferences } = useUIPreferences()
const { isListening, metrics, startListening, stopListening, error: audioError } = useAudioReactive()

// Stimuli state (Environment)
const isHovered = ref(false)
const isPressed = ref(false)
const manualPulse = ref(0) 

// Design System Presets
const stateConfig = {
  idle:      { speed: 0.05, warp: 0.45, threshold: 0.52, color: [0, 0, 0] as [number, number, number] },
  listening: { speed: 0.10, warp: 0.55, threshold: 0.50, color: [0, 0, 0] as [number, number, number] },
  thinking:  { speed: 0.14, warp: 0.85, threshold: 0.53, color: [0, 0, 0] as [number, number, number] },
  speaking:  { speed: 0.12, warp: 0.65, threshold: 0.50, color: [0, 0, 0] as [number, number, number] },
  success:   { speed: 0.06, warp: 0.35, threshold: 0.48, color: [0.0, 0.1, 0.0] as [number, number, number] },
  error:     { speed: 0.11, warp: 0.75, threshold: 0.58, color: [0.2, 0.0, 0.0] as [number, number, number] },
  disabled:  { speed: 0.00, warp: 0.10, threshold: 0.50, color: [0, 0, 0] as [number, number, number] },
  analyzing: { speed: 0.08, warp: 1.10, threshold: 0.62, color: [0.05, 0.02, 0.08] as [number, number, number] },
  alert:     { speed: 0.10, warp: 0.70, threshold: 0.50, color: [0, 0.15, 0.1] as [number, number, number] },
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
  speed: 0.05,
  scale: 1.5,
  warpStrength: 0.45,
  warpScale: 1.2,
  threshold: 0.52,
  edgeSoftness: 0.06,
  invert: false,
  seed: props.seed || (Math.random() * 100),
  aspectRatio: 1.0,
  color: [...stateConfig.idle.color],
  symmetry: preferences.value.orbStyle === 'rorschach',
  focusCount: 1,
  focusPointA: [0.5, 0.5],
  focusPointB: [0.5, 0.5],
  focusStrength: 1,
})

const sphereScale = ref(1.0)
const highlightIntensity = ref(0.5)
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

// --- Watchers ---
watch(() => props.state, () => {
  handleAudioState()
  sphereScale.value = 1.15
  setTimeout(() => sphereScale.value = 1.0, 300)
})

watch(() => props.audioReactive, handleAudioState)
watch(() => props.seed, (s) => { if(s !== undefined) currentParams.value.seed = s })

watch(() => preferences.value.orbStyle, (style) => {
  currentParams.value.symmetry = style === 'rorschach'
})

watch(audioError, (err) => {
   if(err) emit('onAudioError', err)
})

// --- Handlers ---
function handleAudioState() {
  // Logo variant never uses audio
  if (props.variant === 'logo') return
  
  const needsMic = props.audioReactive && props.audioSource === 'mic' && props.state === 'listening'
  
  if (needsMic && !isListening.value) {
      startListening().catch(() => emit('onMicPermissionNeeded'))
  } else if (!needsMic && isListening.value) {
      stopListening()
  }
}

function handleResize() {
  if (!canvasRef.value || !rootEl.value) return
  const dpr = Math.min(window.devicePixelRatio || 1, 2)
  const width = rootEl.value.clientWidth || 64
  const height = rootEl.value.clientHeight || 64
  canvasRef.value.width = width * dpr
  canvasRef.value.height = height * dpr
  currentParams.value.aspectRatio = width / height
}

function handlePointerDown() {
    isPressed.value = true
    manualPulse.value = 1.0
}
function handlePointerUp() {
    isPressed.value = false
}

function checkHoverState() {
  // Force re-check of hover state by checking if mouse is currently over element
  if (!rootEl.value) return
  
  // Add a one-time mousemove listener to detect current mouse position
  const handleMove = (e: MouseEvent) => {
    if (!rootEl.value) return
    const rect = rootEl.value.getBoundingClientRect()
    const isOver = e.clientX >= rect.left && e.clientX <= rect.right &&
                   e.clientY >= rect.top && e.clientY <= rect.bottom
    
    if (isOver && !isHovered.value) {
      isHovered.value = true
    }
    
    // Remove listener after check
    window.removeEventListener('pointermove', handleMove)
  }
  
  window.addEventListener('pointermove', handleMove, { once: true })
  
  // Also trigger a synthetic move to check immediately
  const syntheticEvent = new MouseEvent('pointermove', {
    bubbles: true,
    cancelable: true,
    clientX: window.innerWidth / 2,
    clientY: window.innerHeight / 2
  })
  window.dispatchEvent(syntheticEvent)
}

// --- Render Loop ---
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
        // If the device consistently can't hold the 30fps loop, enable low-power mode.
        if (slowFrames >= 10) {
          lowPowerMode.value = true
          writeStoredLowPower(true)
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
  const style = preferences.value.orbStyle
  const editableState = configurableStates.has(props.state as OrbFineTuningState)
    ? (props.state as OrbFineTuningState)
    : null
  const stateOverride = editableState ? props.stateTuning?.[editableState] : null
  const stateColor = stateOverride ? hexToRgbUnit(stateOverride.color_hex) : baseTarget.color
  const stateFocusPoints = stateOverride?.focus_points?.length ? stateOverride.focus_points : [{ x: 0.5, y: 0.5 }]
  const primaryFocus = stateFocusPoints[0] || { x: 0.5, y: 0.5 }
  const secondaryFocus = stateFocusPoints[1] || primaryFocus

  const stateMotionSpeed = stateOverride?.motion_speed ?? baseTarget.speed
  const stateFlowDirection = stateOverride?.flow_direction ?? 1
  const stateResponseIntensity = stateOverride?.response_intensity ?? 1
  const stateReactionSpeed = stateOverride?.reaction_speed ?? 1

  const motionSpeed = Math.max(0.2, props.motionSpeed)
  const flowDirection = props.flowDirection * stateFlowDirection
  const responseIntensity = props.responseIntensity * stateResponseIntensity
  const reactionSpeed = Math.max(0.4, props.reactionSpeed * stateReactionSpeed)
  
  let targetWarp = stateOverride?.warp ?? baseTarget.warp
  let targetSpeed = stateMotionSpeed * motionSpeed
  let targetThreshold = stateOverride?.threshold ?? baseTarget.threshold
  const softnessBoost = lowPowerMode.value ? 0.06 : 0
  let targetSoftness = (stateOverride?.edge_softness ?? 0.06) + softnessBoost

  if (style === 'rorschach') {
    targetWarp *= 1.5
    targetSpeed *= 0.7
    targetThreshold += 0.05
  }

  const lerp = (a: number, b: number, t: number) => a + (b - a) * t

  // 1. Audio Modifiers
  let audioWarpMod = 0
  let audioSpeedMod = 0
  let audioThresholdMod = 0
  let audioScalePulse = 0
  
  if (props.audioReactive && (isListening.value || props.state === 'speaking')) {
     const m = metrics.value
     audioWarpMod = ((m.bass * 0.6) + (m.onset * 0.5)) * responseIntensity
     audioSpeedMod = (m.mid * 0.6) * responseIntensity
     audioThresholdMod = (m.level * -0.08) * responseIntensity
     audioScalePulse = (m.level * 0.15) * responseIntensity
     if (m.onset > 0.4) highlightIntensity.value = 1.0 
  }

  // 2. Stimuli Modifiers (Environment)
  let stimuliWarp = 0
  let stimuliSpeed = 0
  if (isHovered.value) {
     stimuliWarp += 0.045 * responseIntensity
     stimuliSpeed += 0.005 * responseIntensity
  }
  if (isPressed.value || manualPulse.value > 0.05) {
     stimuliWarp += manualPulse.value * responseIntensity
     manualPulse.value = lerp(manualPulse.value, 0, dt * 8)
  }

  highlightIntensity.value = lerp(highlightIntensity.value, isHovered.value ? 0.8 : 0.5, dt * 5)

  // 3. Interpolate Parameters
  const smoothFactor = Math.max(0.5, 6.0 * dt * reactionSpeed)
  
  // Logo variant: 50% speed, no interactivity
  const speedMultiplier = props.variant === 'logo' ? 0.5 : 1.0
  const actualSpeed = (targetSpeed + audioSpeedMod + stimuliSpeed) * speedMultiplier * flowDirection
  currentParams.value.time += actualSpeed * dt
  
  currentParams.value.speed = lerp(currentParams.value.speed, actualSpeed, smoothFactor)
  currentParams.value.warpStrength = lerp(currentParams.value.warpStrength, targetWarp + audioWarpMod + stimuliWarp, smoothFactor)
  currentParams.value.threshold = lerp(currentParams.value.threshold, targetThreshold + audioThresholdMod, smoothFactor)
  currentParams.value.edgeSoftness = lerp(currentParams.value.edgeSoftness, targetSoftness, smoothFactor)
  currentParams.value.focusCount = stateFocusPoints.length > 1 ? 2 : 1
  currentParams.value.focusPointA = [primaryFocus.x, primaryFocus.y]
  currentParams.value.focusPointB = [secondaryFocus.x, secondaryFocus.y]
  currentParams.value.focusStrength = responseIntensity
  
  // Interpolate Color
  currentParams.value.color[0] = lerp(currentParams.value.color[0], stateColor[0], smoothFactor)
  currentParams.value.color[1] = lerp(currentParams.value.color[1], stateColor[1], smoothFactor)
  currentParams.value.color[2] = lerp(currentParams.value.color[2], stateColor[2], smoothFactor)

  // Logo variant: no scale changes
  const targetScale = props.variant === 'logo' ? 1.0 : (1.0 + audioScalePulse) * (isHovered.value ? 1.08 : 1.0)
  sphereScale.value = lerp(sphereScale.value, targetScale, smoothFactor * 3)
}

const wrapperStyle = computed(() => {
    const s = typeof props.size === 'number' ? `${props.size}px` : props.size
    return { width: s, height: s }
})

const innerStyle = computed(() => ({
    transform: `scale(${sphereScale.value})`
}))

const textureStyle = computed(() => ({
    backgroundImage: `url("data:image/svg+xml,%3Csvg width='4' height='4' viewBox='0 0 4 4' xmlns='http://www.w3.org/2000/svg'%3E%3Cpath d='M1 3h1v1H1V3zm2-2h1v1H3V1z' fill='%2394a3b8' fill-opacity='0.4'/%3E%3C/svg%3E")`,
    backgroundSize: '4px 4px'
}))

// Expose method for parent to trigger hover state check
defineExpose({
  checkHoverState
})

</script>

<template>
  <div 
    ref="rootEl"
    class="assistant-orb relative z-[10] rounded-full select-none cursor-pointer group transition-transform duration-300 ease-out hover:scale-110 active:scale-95 pointer-events-auto"
    :style="wrapperStyle"
    role="button"
    aria-label="AI Assistant"
    @pointerenter="isHovered = true"
    @pointerleave="isHovered = false; isPressed = false"
    @pointerdown="handlePointerDown"
    @pointerup="handlePointerUp"
  >
    <!-- Use pointer-events-none on inner content to ensure events hit root -->
    <div class="assistant-orb-inner w-full h-full rounded-full pointer-events-none" :style="innerStyle">
      <!-- 1. Background / Base Volume -->
      <div class="absolute inset-0 rounded-full overflow-hidden sphere-volume bg-white neumorphic-base">
         <div 
           class="absolute inset-0 pointer-events-none opacity-[0.3] mix-blend-multiply"
           :style="textureStyle"
         ></div>
         <div class="absolute inset-0 bg-gradient-radial from-transparent via-white/50 to-slate-200/80"></div>
      </div>
      
      <!-- 2. WebGL Inkblot Layer -->
      <div class="absolute inset-0 rounded-full overflow-hidden mask-layer border border-black/5">
          <canvas ref="canvasRef" class="w-full h-full opacity-80 mix-blend-multiply transition-opacity duration-500"></canvas>
      </div>
  
      <!-- 3. Sphere Overlay Effects -->
      <div class="absolute inset-0 rounded-full pointer-events-none">
          <div class="absolute inset-0 rounded-full shadow-[inset_0_2px_8px_rgba(0,0,0,0.1)]"></div>
          <div 
              class="absolute top-[10%] left-[15%] w-[45%] h-[30%] bg-white rounded-full blur-xl filter brightness-125 transition-opacity duration-300"
              :style="{ opacity: highlightIntensity }"
          ></div>
          <div class="absolute bottom-0 w-full h-[50%] bg-gradient-to-t from-black/5 to-transparent blur-md"></div>
      </div>
          
      <!-- 4. Status Badge -->
      <div v-if="props.state === 'listening'" class="absolute -bottom-1 -right-1">
          <span class="flex h-4 w-4">
            <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75"></span>
            <span class="relative inline-flex rounded-full h-4 w-4 bg-rose-500 border-2 border-white shadow-sm"></span>
          </span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.bg-gradient-radial {
    background-image: radial-gradient(circle at 35% 35%, rgba(255,255,255,0.1) 0%, rgba(255,255,255,0) 50%, rgba(0,0,0,0.2) 100%);
}
.neumorphic-base {
    background: linear-gradient(135deg, rgba(255,255,255,0.05) 0%, rgba(255,255,255,0.01) 100%);
    box-shadow: 
      0 10px 30px rgba(0, 0, 0, 0.2),
      inset 0 1px 1px rgba(255, 255, 255, 0.1);
    transition: all 0.5s cubic-bezier(0.16, 1, 0.3, 1);
}
.assistant-orb:hover .neumorphic-base {
    box-shadow: 
      0 20px 40px rgba(0, 0, 0, 0.3),
      inset 0 1px 2px rgba(255, 255, 255, 0.2);
    background: linear-gradient(135deg, rgba(255,255,255,0.08) 0%, rgba(255,255,255,0.02) 100%);
}
.mask-layer {
    mask-image: radial-gradient(circle at center, white 0%, black 100%);
    -webkit-mask-image: -webkit-radial-gradient(circle at center, white 0%, black 100%);
}
</style>
