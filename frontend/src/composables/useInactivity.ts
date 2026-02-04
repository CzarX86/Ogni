import { ref, onMounted, onUnmounted } from 'vue'

export function useInactivity(timeoutMs: number) {
  const isInactive = ref(false)
  let timeoutId: number | null = null

  const resetTimeout = () => {
    isInactive.value = false
    if (timeoutId) clearTimeout(timeoutId)
    timeoutId = window.setTimeout(() => {
      isInactive.value = true
    }, timeoutMs)
  }

  const events = ['mousedown', 'mousemove', 'keypress', 'scroll', 'touchstart']

  onMounted(() => {
    events.forEach(event => {
      window.addEventListener(event, resetTimeout)
    })
    resetTimeout()
  })

  onUnmounted(() => {
    events.forEach(event => {
      window.removeEventListener(event, resetTimeout)
    })
    if (timeoutId) clearTimeout(timeoutId)
  })

  return { 
    isInactive,
    resetInactivity: resetTimeout
  }
}
