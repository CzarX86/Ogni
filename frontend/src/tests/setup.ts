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

// mock firebase/auth functions used in login
vi.mock('firebase/auth', () => {
  const original = vi.importActual<any>('firebase/auth')
  return {
    ...original,
    GoogleAuthProvider: vi.fn().mockImplementation(() => ({ })),
    signInWithPopup: vi.fn(),
    signInWithRedirect: vi.fn(),
    getRedirectResult: vi.fn().mockResolvedValue({}),
  }
})
