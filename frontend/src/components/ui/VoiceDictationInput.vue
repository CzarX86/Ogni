<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { ArrowUp, Mic, Pause, Play, X } from 'lucide-vue-next'
import { toast } from '@/components/ui/sonner'
import { useAudioReactive } from '@/composables/useAudioReactive'

const props = withDefaults(defineProps<{
  modelValue?: string
  theme?: 'light' | 'dark'
  previewPlaceholder?: string
  startTitle?: string
  disabled?: boolean
}>(), {
  modelValue: '',
  theme: 'light',
  previewPlaceholder: 'Dite sua mensagem',
  startTitle: 'Iniciar ditado por voz',
  disabled: false,
})

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void
}>()

const dictationState = ref<'idle' | 'recording' | 'paused'>('idle')
const isSpeechRecognitionSupported = ref(false)
const speechRecognition = ref<any | null>(null)
const dictationTextBuffer = ref('')
const dictationInterimBuffer = ref('')
const dictationSeconds = ref(0)
const isFinalizingDictation = ref(false)
let dictationTimer: ReturnType<typeof setInterval> | null = null
const dictationWaveHistory = ref<number[]>([])
let dictationWaveSampler: ReturnType<typeof setInterval> | null = null
let dictationFinalizeResolver: (() => void) | null = null
let dictationFinalizeTimeout: ReturnType<typeof setTimeout> | null = null
let dictationFinalizeSettleTimeout: ReturnType<typeof setTimeout> | null = null
let dictationFinalizeStopTimeout: ReturnType<typeof setTimeout> | null = null
let dictationFinalizeEnded = false
let dictationLastResultAt = 0
let isRecognitionRunning = false

const FINALIZE_MAX_WAIT_MS = 2600
const FINALIZE_SETTLE_MS = 360
const FINALIZE_PRE_STOP_GRACE_MS = 700

const { metrics: audioMetrics, startListening: startAudioMeter, stopListening: stopAudioMeter } = useAudioReactive()

const isDictating = computed(() => dictationState.value === 'recording')
const isDictationSessionActive = computed(() => dictationState.value !== 'idle')
const dictationTimeLabel = computed(() => {
  const total = dictationSeconds.value
  const minutes = Math.floor(total / 60)
  const seconds = total % 60
  return `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`
})
const dictationWaveBars = computed(() => dictationWaveHistory.value)
const dictationPreviewText = computed(() => normalizeSpeechChunk(`${dictationTextBuffer.value} ${dictationInterimBuffer.value}`))

const palette = computed(() => {
  if (props.theme === 'dark') {
    return {
      previewText: 'text-[10px] text-slate-300 truncate mb-1.5 px-1',
      timeline: 'absolute inset-x-0 top-1/2 -translate-y-1/2 border-t border-dashed border-slate-600/75',
      bar: 'w-[2px] rounded-full bg-emerald-300/85 transition-all duration-150',
      timer: 'text-[13px] font-medium leading-none text-slate-300 tabular-nums min-w-[38px] text-right',
      idleButton: 'inline-flex h-8 w-8 items-center justify-center rounded-full border border-slate-600/80 bg-slate-900 text-slate-300 transition-all hover:bg-slate-800 hover:text-white disabled:cursor-not-allowed disabled:opacity-45',
      pauseButton: 'inline-flex h-8 w-8 items-center justify-center rounded-full bg-slate-700 text-slate-100 transition-all hover:bg-slate-600 disabled:cursor-not-allowed disabled:opacity-45',
      discardButton: 'inline-flex h-8 w-8 items-center justify-center rounded-full border border-slate-600/85 bg-slate-900 text-slate-300 transition-all hover:border-rose-400/70 hover:bg-rose-500/15 hover:text-rose-200 disabled:cursor-not-allowed disabled:opacity-45',
      sendButton: 'inline-flex h-8 w-8 items-center justify-center rounded-full bg-emerald-500 text-slate-950 transition-all hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-45',
    }
  }
  return {
    previewText: 'text-[10px] text-slate-500 truncate mb-1.5 px-1',
    timeline: 'absolute inset-x-0 top-1/2 -translate-y-1/2 border-t border-dashed border-slate-400/55',
    bar: 'w-[2px] rounded-full bg-slate-700/85 transition-all duration-150',
    timer: 'text-[13px] font-medium leading-none text-slate-500 tabular-nums min-w-[38px] text-right',
    idleButton: 'inline-flex h-8 w-8 items-center justify-center rounded-full border border-slate-200/80 bg-white text-slate-500 transition-all hover:bg-slate-50 hover:text-slate-700 disabled:cursor-not-allowed disabled:opacity-50',
    pauseButton: 'inline-flex h-8 w-8 items-center justify-center rounded-full bg-slate-200/90 text-slate-700 transition-all hover:bg-slate-300 disabled:cursor-not-allowed disabled:opacity-50',
    discardButton: 'inline-flex h-8 w-8 items-center justify-center rounded-full border border-slate-200/90 bg-white text-slate-500 transition-all hover:border-red-200 hover:bg-red-50 hover:text-red-600 disabled:cursor-not-allowed disabled:opacity-50',
    sendButton: 'inline-flex h-8 w-8 items-center justify-center rounded-full bg-slate-900 text-white transition-all hover:bg-black disabled:cursor-not-allowed disabled:opacity-50',
  }
})

const getSpeechRecognitionCtor = () => {
  const speechWindow = window as any
  return speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition || null
}

const normalizeSpeechChunk = (text: string) => {
  return String(text || '')
    .replace(/\s+/g, ' ')
    .trim()
}

const appendToDictationBuffer = (chunk: string) => {
  const normalized = normalizeSpeechChunk(chunk)
  if (!normalized) return
  const base = dictationTextBuffer.value.trimEnd()
  dictationTextBuffer.value = base ? `${base} ${normalized}` : normalized
}

const clearFinalizeWait = () => {
  if (dictationFinalizeTimeout) {
    clearTimeout(dictationFinalizeTimeout)
    dictationFinalizeTimeout = null
  }
  if (dictationFinalizeStopTimeout) {
    clearTimeout(dictationFinalizeStopTimeout)
    dictationFinalizeStopTimeout = null
  }
  if (dictationFinalizeSettleTimeout) {
    clearTimeout(dictationFinalizeSettleTimeout)
    dictationFinalizeSettleTimeout = null
  }
  dictationFinalizeResolver = null
  dictationFinalizeEnded = false
  dictationLastResultAt = 0
  isFinalizingDictation.value = false
}

const resolveFinalizeWait = () => {
  const resolver = dictationFinalizeResolver
  clearFinalizeWait()
  if (resolver) resolver()
}

const scheduleFinalizeSettleCheck = (delayMs = FINALIZE_SETTLE_MS) => {
  if (!isFinalizingDictation.value) return
  if (dictationFinalizeSettleTimeout) {
    clearTimeout(dictationFinalizeSettleTimeout)
  }
  dictationFinalizeSettleTimeout = setTimeout(() => {
    if (!isFinalizingDictation.value) return
    if (!dictationFinalizeEnded) return
    const elapsedSinceLastResult = Date.now() - dictationLastResultAt
    if (elapsedSinceLastResult >= FINALIZE_SETTLE_MS) {
      resolveFinalizeWait()
      return
    }
    scheduleFinalizeSettleCheck(FINALIZE_SETTLE_MS - elapsedSinceLastResult)
  }, Math.max(0, delayMs))
}

const startDictationTimer = () => {
  if (dictationTimer) return
  dictationTimer = setInterval(() => {
    dictationSeconds.value += 1
  }, 1000)
}

const sampleDictationWave = () => {
  const energy =
    (audioMetrics.value.level || 0) * 0.65 +
    (audioMetrics.value.mid || 0) * 0.2 +
    (audioMetrics.value.bass || 0) * 0.15
  const normalized = Math.max(0, Math.min(1, energy))
  const height = Math.round(2 + normalized * 12)
  dictationWaveHistory.value.push(height)
  if (dictationWaveHistory.value.length > 120) {
    dictationWaveHistory.value.shift()
  }
}

const startDictationWaveSampler = () => {
  if (dictationWaveSampler) return
  sampleDictationWave()
  dictationWaveSampler = setInterval(sampleDictationWave, 120)
}

const stopDictationWaveSampler = () => {
  if (!dictationWaveSampler) return
  clearInterval(dictationWaveSampler)
  dictationWaveSampler = null
}

const stopDictationTimer = () => {
  if (!dictationTimer) return
  clearInterval(dictationTimer)
  dictationTimer = null
}

const startRecognition = () => {
  if (!speechRecognition.value) return
  try {
    speechRecognition.value.start()
  } catch {
    // No-op: some browsers throw if called while already active.
  }
}

const stopRecognition = () => {
  if (!speechRecognition.value) return
  try {
    speechRecognition.value.stop()
  } catch {
    // no-op
  }
}

const initRecognition = () => {
  const SpeechRecognitionCtor = getSpeechRecognitionCtor()
  if (!SpeechRecognitionCtor) {
    toast.error('Ditado por voz não é suportado neste navegador.')
    return false
  }

  const recognition = new SpeechRecognitionCtor()
  speechRecognition.value = recognition
  recognition.lang = 'pt-BR'
  recognition.continuous = true
  recognition.interimResults = true
  recognition.maxAlternatives = 1

  recognition.onstart = () => {
    isRecognitionRunning = true
    dictationState.value = 'recording'
  }

  recognition.onresult = (event: any) => {
    let finalChunk = ''
    let interimChunk = ''
    for (let i = event.resultIndex; i < event.results.length; i += 1) {
      const result = event.results[i]
      if (result?.isFinal && result[0]?.transcript) {
        finalChunk += ` ${String(result[0].transcript)}`
      } else if (result && result[0]?.transcript) {
        interimChunk += ` ${String(result[0].transcript)}`
      }
    }
    appendToDictationBuffer(finalChunk)
    dictationInterimBuffer.value = normalizeSpeechChunk(interimChunk)
    dictationLastResultAt = Date.now()
    if (isFinalizingDictation.value) {
      scheduleFinalizeSettleCheck()
    }
  }

  recognition.onerror = (event: any) => {
    const errorCode = String(event?.error || '')
    if (errorCode === 'not-allowed' || errorCode === 'service-not-allowed') {
      toast.error('Permita o uso do microfone para usar o ditado por voz.')
      dictationState.value = 'idle'
      stopDictationTimer()
      stopAudioMeter()
    } else if (errorCode === 'aborted') {
      // no-op
    } else if (errorCode && errorCode !== 'aborted' && errorCode !== 'no-speech') {
      toast.error('Falha no ditado por voz. Tente novamente.')
    }
  }

  recognition.onend = () => {
    isRecognitionRunning = false
    if (isFinalizingDictation.value) {
      dictationFinalizeEnded = true
      scheduleFinalizeSettleCheck()
      return
    }
    if (dictationState.value === 'recording') {
      startRecognition()
    }
  }

  return true
}

const startDictation = async () => {
  if (props.disabled || dictationState.value !== 'idle') return
  if (!initRecognition()) return

  dictationTextBuffer.value = ''
  dictationInterimBuffer.value = ''
  dictationWaveHistory.value = []
  dictationSeconds.value = 0
  dictationState.value = 'recording'
  startDictationTimer()
  startDictationWaveSampler()
  try {
    await startAudioMeter()
  } catch {
    // recognition can still run without meter
  }
  startRecognition()
}

const pauseDictation = () => {
  if (dictationState.value !== 'recording') return
  dictationState.value = 'paused'
  stopDictationTimer()
  stopDictationWaveSampler()
  stopAudioMeter()
  stopRecognition()
}

const resumeDictation = async () => {
  if (props.disabled || dictationState.value !== 'paused') return
  dictationState.value = 'recording'
  startDictationTimer()
  startDictationWaveSampler()
  try {
    await startAudioMeter()
  } catch {
    // no-op
  }
  startRecognition()
}

const resetDictation = () => {
  stopDictationTimer()
  stopDictationWaveSampler()
  stopAudioMeter()
  stopRecognition()
  clearFinalizeWait()
  isRecognitionRunning = false
  speechRecognition.value = null
  dictationState.value = 'idle'
  dictationSeconds.value = 0
  dictationWaveHistory.value = []
}

const flushDictationBufferIntoModel = () => {
  const transcript = normalizeSpeechChunk(`${dictationTextBuffer.value} ${dictationInterimBuffer.value}`)
  if (transcript) {
    const base = String(props.modelValue || '').trimEnd()
    emit('update:modelValue', base ? `${base} ${transcript}` : transcript)
  }
  dictationTextBuffer.value = ''
  dictationInterimBuffer.value = ''
}

const stopDictationCapture = async () => {
  if (dictationState.value === 'idle') return
  const wasRecording = dictationState.value === 'recording'
  dictationState.value = 'paused'
  stopDictationTimer()
  stopDictationWaveSampler()
  stopAudioMeter()
  if (!speechRecognition.value) return
  isFinalizingDictation.value = true
  dictationFinalizeEnded = !isRecognitionRunning
  dictationLastResultAt = Date.now()
  await new Promise<void>((resolve) => {
    dictationFinalizeResolver = resolve
    dictationFinalizeTimeout = setTimeout(() => {
      resolveFinalizeWait()
    }, FINALIZE_MAX_WAIT_MS)
    if (dictationFinalizeEnded) {
      scheduleFinalizeSettleCheck()
      return
    }
    if (wasRecording) {
      dictationFinalizeStopTimeout = setTimeout(() => {
        stopRecognition()
      }, FINALIZE_PRE_STOP_GRACE_MS)
      return
    }
    stopRecognition()
  })
}

const sendDictation = async () => {
  await stopDictationCapture()
  flushDictationBufferIntoModel()
  resetDictation()
}

const cancelDictation = () => {
  dictationTextBuffer.value = ''
  dictationInterimBuffer.value = ''
  resetDictation()
}

const toggleDictation = () => {
  if (props.disabled) return
  if (!isSpeechRecognitionSupported.value) {
    toast.error('Ditado por voz não é suportado neste navegador.')
    return
  }
  if (dictationState.value === 'idle') {
    void startDictation()
    return
  }
  if (dictationState.value === 'paused') {
    void resumeDictation()
    return
  }
  pauseDictation()
}

const isSessionActive = () => isDictationSessionActive.value

defineExpose({
  isSessionActive,
  sendDictation,
  cancelDictation,
  toggleDictation,
  resumeDictation,
  stopDictationCapture,
})

watch(() => props.disabled, (blocked) => {
  if (blocked && isDictationSessionActive.value) {
    cancelDictation()
  }
})

onMounted(() => {
  isSpeechRecognitionSupported.value = Boolean(getSpeechRecognitionCtor())
})

onUnmounted(() => {
  cancelDictation()
})
</script>

<template>
  <div class="px-3 pb-2.5">
    <div v-if="!isDictationSessionActive" class="flex justify-end">
      <button
        type="button"
        :class="palette.idleButton"
        :disabled="disabled || !isSpeechRecognitionSupported"
        :title="startTitle"
        @click="toggleDictation"
      >
        <Mic class="w-3.5 h-3.5" />
      </button>
    </div>

    <template v-else>
      <p :class="palette.previewText">
        {{ dictationPreviewText ? dictationPreviewText : previewPlaceholder }}
      </p>
      <div class="flex items-center gap-2">
        <div class="relative flex-1 min-w-0">
          <div :class="palette.timeline"></div>
          <div class="relative flex items-end justify-end gap-[3px] h-5 overflow-hidden">
            <span
              v-for="(barHeight, idx) in dictationWaveBars"
              :key="`bar-${idx}`"
              :class="palette.bar"
              :style="{ height: `${Math.max(2, Math.min(14, barHeight))}px` }"
            ></span>
          </div>
        </div>
        <span :class="palette.timer">{{ dictationTimeLabel }}</span>
        <button
          type="button"
          :class="palette.pauseButton"
          :disabled="isFinalizingDictation || disabled"
          :title="isDictating ? 'Pausar gravação' : 'Retomar gravação'"
          @click="isDictating ? stopDictationCapture() : resumeDictation()"
        >
          <Pause v-if="isDictating" class="w-3 h-3" />
          <Play v-else class="w-3 h-3" />
        </button>
        <button
          type="button"
          :class="palette.discardButton"
          :disabled="isFinalizingDictation || disabled"
          title="Descartar gravação"
          @click="cancelDictation"
        >
          <X class="w-3.5 h-3.5" />
        </button>
        <button
          type="button"
          :class="palette.sendButton"
          :disabled="isFinalizingDictation || disabled"
          title="Enviar ditado"
          @click="sendDictation"
        >
          <ArrowUp class="w-3.5 h-3.5" />
        </button>
      </div>
    </template>
  </div>
</template>
