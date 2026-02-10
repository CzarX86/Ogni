import { onMounted, onUnmounted } from 'vue'
import { InkblotRenderer, type InkblotParams } from '@/components/assistant/orb/inkblotRenderer'

export function useFavicon() {
  let canvas: HTMLCanvasElement | null = null
  let renderer: InkblotRenderer | null = null
  let animationFrameId: number | null = null
  let link: HTMLLinkElement | null = null

  const params: InkblotParams = {
    time: 0,
    speed: 0.025, // Half of logo speed (very calm)
    scale: 1.5,
    warpStrength: 0.45,
    warpScale: 1.2,
    threshold: 0.52,
    edgeSoftness: 0.06,
    invert: false,
    seed: Math.random() * 100,
    aspectRatio: 1.0,
    color: [0, 0, 0],
    symmetry: false,
    ferrofluid: false
  }

  function updateFavicon() {
    if (!canvas || !renderer || !link) return

    // Render current frame
    renderer.render(params)
    params.time += params.speed * 0.016 // ~60fps

    // Convert canvas to data URL and update favicon
    const dataUrl = canvas.toDataURL('image/png')
    link.href = dataUrl

    // Continue loop at ~15 FPS to save CPU
    setTimeout(() => {
      animationFrameId = requestAnimationFrame(updateFavicon)
    }, 66) // ~15 FPS
  }

  onMounted(() => {
    // Create offscreen canvas for favicon rendering
    canvas = document.createElement('canvas')
    canvas.width = 32
    canvas.height = 32

    renderer = new InkblotRenderer(canvas)

    // Find or create favicon link element
    link = document.querySelector<HTMLLinkElement>('link[rel="icon"]')
    if (!link) {
      link = document.createElement('link')
      link.rel = 'icon'
      link.type = 'image/png'
      document.head.appendChild(link)
    }

    // Start animation loop
    updateFavicon()
  })

  onUnmounted(() => {
    if (animationFrameId) cancelAnimationFrame(animationFrameId)
    renderer?.dispose()
  })

  return {}
}
