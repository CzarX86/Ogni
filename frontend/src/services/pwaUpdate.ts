const UPDATE_GUARD_KEY = 'pwa_update_last_reload_at'
const UPDATE_GUARD_WINDOW_MS = 30_000
const PERIODIC_UPDATE_CHECK_MS = 15 * 60 * 1000
const UPDATE_CHECK_THROTTLE_MS = 10_000

const shouldThrottleReload = () => {
  try {
    const raw = window.sessionStorage.getItem(UPDATE_GUARD_KEY)
    const lastTs = raw ? Number(raw) : 0
    const now = Date.now()
    if (Number.isFinite(lastTs) && now - lastTs < UPDATE_GUARD_WINDOW_MS) return true
    window.sessionStorage.setItem(UPDATE_GUARD_KEY, String(now))
  } catch {
    // Ignore storage failures and proceed with reload.
  }
  return false
}

const baseUrl = import.meta.env.BASE_URL || '/'
const swPath = `${baseUrl.replace(/\/+$/, '')}/sw.js`

export const setupPwaAutoUpdate = () => {
  if (!import.meta.env.PROD) return
  if (typeof window === 'undefined') return
  if (!('serviceWorker' in navigator)) return

  const hadControllerOnBoot = Boolean(navigator.serviceWorker.controller)
  let didReload = false
  let registration: ServiceWorkerRegistration | null = null
  let lastUpdateCheckAt = 0
  let checkingUpdate = false

  const safeReload = () => {
    if (didReload) return
    if (shouldThrottleReload()) return
    didReload = true
    window.location.reload()
  }

  const activateWaitingWorker = () => {
    if (!registration?.waiting) return
    registration.waiting.postMessage({ type: 'SKIP_WAITING' })
  }

  const bindInstallingWorker = (worker: ServiceWorker | null) => {
    if (!worker) return
    worker.addEventListener('statechange', () => {
      if (worker.state === 'installed' && navigator.serviceWorker.controller) {
        activateWaitingWorker()
      }
    })
  }

  const checkForUpdates = async () => {
    if (!registration) return
    const now = Date.now()
    if (checkingUpdate || now - lastUpdateCheckAt < UPDATE_CHECK_THROTTLE_MS) return
    checkingUpdate = true
    lastUpdateCheckAt = now

    try {
      await registration.update()
      activateWaitingWorker()
    } catch (error) {
      console.warn('[PWA] Update check failed:', error)
    } finally {
      checkingUpdate = false
    }
  }

  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (!hadControllerOnBoot) return
    safeReload()
  })

  void navigator.serviceWorker
    .register(swPath)
    .then((reg) => {
      registration = reg
      activateWaitingWorker()
      bindInstallingWorker(reg.installing)
      reg.addEventListener('updatefound', () => {
        bindInstallingWorker(reg.installing)
      })

      window.setInterval(() => {
        void checkForUpdates()
      }, PERIODIC_UPDATE_CHECK_MS)

      document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'visible') {
          void checkForUpdates()
        }
      })

      window.addEventListener('online', () => {
        void checkForUpdates()
      })

      void checkForUpdates()
    })
    .catch((error: unknown) => {
      console.error('[PWA] Service Worker registration failed:', error)
    })
}
