import { evaluateNavigation } from '@/router'
import { authUser } from '@/composables/useAuth'
import { auth } from '@/services/firebase'
import { vi } from 'vitest'

// helper to create a fake route object
function makeRoute(path: string, requiresAuth = false, isPublic = false) {
  return {
    path,
    matched: [{ meta: { requiresAuth } }],
    meta: { public: isPublic },
  }
}

describe('router guard helper', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    authUser.value = null
    // stub auth signOut to be resolved
    vi.spyOn(auth, 'signOut').mockResolvedValue(null as any)
  })

  it('redirects anonymous user from protected route to /login', async () => {
    const r = makeRoute('/dashboard', true, false)
    const result = await evaluateNavigation(r as any)
    expect(result).toBe('/login')
  })

  it('lets public route pass when no user', async () => {
    const r = makeRoute('/', false, true)
    const result = await evaluateNavigation(r as any)
    expect(result).toBe(null)
  })

  it('redirects authenticated to dashboard when hitting landing', async () => {
    authUser.value = { uid: 'u', emailVerified: true } as any
    const r = makeRoute('/', false, true)
    const result = await evaluateNavigation(r as any)
    expect(result).toBe('/dashboard')
  })

  it('redirects verified user on login page to dashboard', async () => {
    authUser.value = { uid: 'u', emailVerified: true } as any
    const r = makeRoute('/login', false, false)
    const result = await evaluateNavigation(r as any)
    expect(result).toBe('/dashboard')
  })

  it('redirects unverified user from protected to verify login', async () => {
    authUser.value = { uid: 'u', emailVerified: false } as any
    const r = makeRoute('/dashboard', true, false)
    const result = await evaluateNavigation(r as any)
    expect(result).toBe('/login?verify=1')
  })
})