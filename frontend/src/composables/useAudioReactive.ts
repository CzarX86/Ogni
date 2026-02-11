import { ref, onUnmounted, type Ref } from 'vue'

export interface AudioMetrics {
  level: number    // RMS / exact volume (0..1)
  bass: number     // 60-200Hz energy (0..1)
  mid: number      // 200-2000Hz (0..1)
  treble: number   // 2k-8kHz (0..1)
  onset: number    // Recent transient/beat strength (0..1)
}

export type AudioSourceType = 'mic' | 'tts' | 'none'

interface UseAudioReactiveReturn {
  isListening: Ref<boolean>
  metrics: Ref<AudioMetrics>
  startListening: () => Promise<void>
  stopListening: () => void
  connectMediaElement: (element: HTMLMediaElement) => void
  disconnectMediaElement: () => void
  error: Ref<string | null>
}

// EMA smoothing factor (0.1 = heavy smoothing, 0.9 = little smoothing)
const SMOOTHING_FACTOR = 0.3
const FFT_SIZE = 1024
const ONSET_THRESHOLD = 0.05
const ONSET_COOLDOWN = 150 // ms
const AUDIO_FPS = 30
const AUDIO_FRAME_MS = 1000 / AUDIO_FPS

export function useAudioReactive(): UseAudioReactiveReturn {
  const isListening = ref(false)
  const error = ref<string | null>(null)
  
  // Reactive metrics state
  const metrics = ref<AudioMetrics>({
    level: 0,
    bass: 0,
    mid: 0,
    treble: 0,
    onset: 0
  })

  // Internal Audio Context & Nodes
  let audioContext: AudioContext | null = null
  let analyser: AnalyserNode | null = null
  let sourceNode: MediaStreamAudioSourceNode | MediaElementAudioSourceNode | null = null
  let dataArray: Uint8Array | null = null
  let animationFrameId: number | null = null
  let lastUpdate = 0
  let micDenied = false
  
  // Smoothing state
  let smoothedLevel = 0
  let smoothedBass = 0
  let smoothedMid = 0
  let smoothedTreble = 0
  
  // Onset detection state
  let lastNoteTime = 0
  let previousLevel = 0

  const initAudioContext = () => {
    if (!audioContext) {
      audioContext = new (window.AudioContext || (window as any).webkitAudioContext)()
    }
    if (audioContext.state === 'suspended') {
      audioContext.resume()
    }
  }

  const setupAnalyser = () => {
    if (!audioContext) return
    analyser = audioContext.createAnalyser()
    analyser.fftSize = FFT_SIZE
    analyser.smoothingTimeConstant = 0.8
    const bufferLength = analyser.frequencyBinCount
    dataArray = new Uint8Array(bufferLength)
  }

  const calculateEnergy = (startFreq: number, endFreq: number): number => {
    if (!analyser || !dataArray || !audioContext) return 0
    
    const sampleRate = audioContext.sampleRate
    const bufferLength = analyser.frequencyBinCount
    const nyquist = sampleRate / 2
    
    // Convert current freq range to bin indices
    const startBin = Math.floor((startFreq / nyquist) * bufferLength)
    const endBin = Math.floor((endFreq / nyquist) * bufferLength)
    
    let sum = 0
    const count = endBin - startBin + 1
    
    if (count <= 0) return 0

    for (let i = startBin; i <= endBin; i++) {
        const val = dataArray[i]
        if (typeof val === 'number') sum += val
    }
    
    // Normalize to 0..1 (255 is max byte value)
    return (sum / count) / 255
  }

  const updateLoop = (timestamp: number) => {
    if (!analyser || !dataArray) return
    if (document.hidden) {
      animationFrameId = requestAnimationFrame(updateLoop)
      return
    }
    if (timestamp - lastUpdate < AUDIO_FRAME_MS) {
      animationFrameId = requestAnimationFrame(updateLoop)
      return
    }
    lastUpdate = timestamp

    // Get time domain data for RMS/Level
    analyser.getByteTimeDomainData(dataArray as any)
    let sum = 0
    for(let i = 0; i < dataArray.length; i++) {
        const byteValue = dataArray[i]
        if (typeof byteValue === 'number') {
            const v = (byteValue - 128) / 128
            sum += v * v
        }
    }
    const rms = Math.sqrt(sum / dataArray.length)
    
    // Get frequency data for bands
    analyser.getByteFrequencyData(dataArray as any)
    
    // Calculate raw energies
    const currentBass = calculateEnergy(60, 200)
    const currentMid = calculateEnergy(200, 2000)
    const currentTreble = calculateEnergy(2000, 8000)
    
    // --- Smoothing (Exponential Moving Average) ---
    // val = prev + alpha * (cur - prev)
    smoothedLevel += SMOOTHING_FACTOR * (rms - smoothedLevel)
    smoothedBass += SMOOTHING_FACTOR * (currentBass - smoothedBass)
    smoothedMid += SMOOTHING_FACTOR * (currentMid - smoothedMid)
    smoothedTreble += SMOOTHING_FACTOR * (currentTreble - smoothedTreble)

    // Ensure non-negative
    smoothedLevel = Math.max(0, smoothedLevel)
    
    // --- Onset Detection (simple flux) ---
    const now = performance.now()
    let currentOnset = 0
    const levelDiff = smoothedLevel - previousLevel
    
    // If rising edge significantly and cooled down
    if (levelDiff > ONSET_THRESHOLD && (now - lastNoteTime > ONSET_COOLDOWN)) {
        currentOnset = Math.min(1, levelDiff * 4) // Scale up check
        lastNoteTime = now
    }
    previousLevel = smoothedLevel
    
    // Decay visual onset quickly
    if (metrics.value.onset > 0.01) {
        metrics.value.onset *= 0.8 
    }
    if (currentOnset > metrics.value.onset) {
        metrics.value.onset = currentOnset
    }

    // Update exposed refs
    metrics.value.level = smoothedLevel
    metrics.value.bass = smoothedBass
    metrics.value.mid = smoothedMid
    metrics.value.treble = smoothedTreble
    
    // Gate noise
    if (metrics.value.level < 0.01) metrics.value.level = 0
    
    animationFrameId = requestAnimationFrame(updateLoop)
  }

  const startListening = async () => {
    try {
      if (micDenied && navigator.permissions?.query) {
        try {
          const status = await navigator.permissions.query({ name: 'microphone' as PermissionName })
          if (status.state === 'granted') micDenied = false
        } catch {
          // ignore permission query errors
        }
      }
      if (micDenied) return
      error.value = null
      initAudioContext()
      if (!navigator.mediaDevices?.getUserMedia) {
        error.value = 'Microphone not supported in this browser.'
        return
      }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      
      setupAnalyser()
      if (audioContext && analyser) {
          sourceNode = audioContext.createMediaStreamSource(stream)
          sourceNode.connect(analyser)
          
          isListening.value = true
          updateLoop(performance.now())
      }
      
    } catch (e: any) {
      const errName = e?.name || ''
      if (errName === 'NotAllowedError' || errName === 'SecurityError') {
        micDenied = true
        error.value = 'Microphone permission denied.'
        isListening.value = false
        return
      }
      if (errName === 'NotFoundError' || errName === 'DevicesNotFoundError') {
        error.value = 'No microphone device found.'
        isListening.value = false
        return
      }
      console.error('Microphone access error:', e)
      error.value = 'Microphone access needed for reactive mode.'
      isListening.value = false
    }
  }
  
  const connectMediaElement = (element: HTMLMediaElement) => {
      try {
          if (sourceNode) disconnectMediaElement() // Clear previous
          
          initAudioContext()
          setupAnalyser()
          
          if (audioContext && analyser) {
             // CAUTION: createMediaElementSource can be tricky with CORS audio
             // Make sure element has crossOrigin="anonymous" if needed
             sourceNode = audioContext.createMediaElementSource(element)
             sourceNode.connect(analyser)
             // Typically we also need to connect to destination to hear it
             sourceNode.connect(audioContext.destination)
             
             isListening.value = true
             updateLoop(performance.now())
          }
      } catch (e) {
          console.error("Failed to connect media element", e)
      }
  }

  const stopListening = () => {
    isListening.value = false
    if (animationFrameId) cancelAnimationFrame(animationFrameId)
    
    if (sourceNode) {
        sourceNode.disconnect()
        sourceNode = null
    }
    // We generally don't close AudioContext to reuse it, but suspend it
    if (audioContext) audioContext.suspend()
    
    // Reset metrics
    metrics.value = { level: 0, bass: 0, mid: 0, treble: 0, onset: 0 }
  }
  
  const disconnectMediaElement = stopListening

  onUnmounted(() => {
    stopListening()
  })

  return {
    isListening,
    metrics,
    startListening,
    stopListening,
    connectMediaElement,
    disconnectMediaElement,
    error
  }
}
