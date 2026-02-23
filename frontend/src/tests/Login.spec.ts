import { mount } from '@vue/test-utils'
import Login from '../views/Login.vue'
import { vi } from 'vitest'
import { auth } from '../services/firebase'
import { signInWithPopup, signInWithRedirect, getRedirectResult } from 'firebase/auth'

// helpers to set environment
function setEnv(key: string, value: string | undefined) {
  Object.defineProperty(import.meta, 'env', {
    value: {...import.meta.env, [key]: value},
    configurable: true,
  })
}

describe('Login.vue', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    // reset to default safe values
    setEnv('VITE_FIREBASE_AUTH_DOMAIN', 'example.firebaseapp.com')
    setEnv('VITE_FIREBASE_PROJECT_ID', 'prod-123')
  })

  it('shows google button when enabled', () => {
    const wrapper = mount(Login)
    expect(wrapper.text()).toContain('Continuar com Google')
  })

  it('hides google button when emulator project', () => {
    setEnv('VITE_FIREBASE_PROJECT_ID', 'demo-abc')
    const wrapper = mount(Login)
    expect(wrapper.text()).not.toContain('Continuar com Google')
    expect(wrapper.text()).toContain('Google login desativado')
  })

  it('calls signInWithPopup when clicking google and not mobile', async () => {
    const wrapper = mount(Login)
    await wrapper.find('button').trigger('click')
    expect(signInWithPopup).toHaveBeenCalled()
  })

  it('pushes dashboard on successful popup', async () => {
    const router = { push: vi.fn() }
    vi.mocked(signInWithPopup).mockResolvedValue({ user: { uid: 'abc' } })
    vi.mock('vue-router', async () => ({ useRouter: () => router, useRoute: () => ({ query: {} }) }))
    const wrapper = mount(Login)
    await wrapper.find('button').trigger('click')
    expect(router.push).toHaveBeenCalledWith('/dashboard')
  })
})
