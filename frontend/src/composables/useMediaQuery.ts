import { ref, onMounted, onUnmounted } from 'vue'

export function useMediaQuery(query: string) {
  const matches = ref(false)

  const update = () => {
    matches.value = window.matchMedia(query).matches
  }

  onMounted(() => {
    update()
    const mql = window.matchMedia(query)
    mql.addEventListener('change', update)
  })

  onUnmounted(() => {
    window.matchMedia(query).removeEventListener('change', update)
  })

  return matches
}
