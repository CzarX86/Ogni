import { ref, onMounted, onUnmounted } from 'vue'

// Global shared state
const isVisible = ref(false)
const text = ref('')
const x = ref(0)
const y = ref(0)

export function useMagneticTooltip() {
  const OFFSET = 12

  const updatePosition = (e: MouseEvent) => {
    let nextX = e.clientX + OFFSET
    let nextY = e.clientY + OFFSET

    // Basic bounds checking
    const pad = 20
    const estimatedWidth = 160
    if (nextX + estimatedWidth > window.innerWidth - pad) {
      nextX = e.clientX - estimatedWidth - OFFSET
    }

    x.value = nextX
    y.value = nextY
  }

  const show = (tooltipText: string) => {
    text.value = tooltipText
    isVisible.value = true
  }

  const hide = () => {
    isVisible.value = false
  }

  onMounted(() => {
    window.addEventListener('mousemove', updatePosition)
  })

  onUnmounted(() => {
    window.removeEventListener('mousemove', updatePosition)
  })

  return {
    isVisible,
    text,
    x,
    y,
    show,
    hide
  }
}
