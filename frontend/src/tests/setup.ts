import { vi } from 'vitest'

// stub vue-router push
vi.mock('vue-router', async () => {
  const actual = await vi.importActual<any>('vue-router')
  return {
    ...actual,
    useRouter: () => ({push: vi.fn()}),
    useRoute: () => ({query: {}}),
  }
})
