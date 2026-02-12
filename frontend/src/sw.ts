/// <reference lib="webworker" />

declare let self: ServiceWorkerGlobalScope & {
  __WB_MANIFEST?: Array<string | { url: string; revision?: string | null }>
}

const PRECACHE_PREFIX = 'psico-precache-'
const manifestEntries = self.__WB_MANIFEST || []

const manifestUrls = Array.from(
  new Set(
    manifestEntries
      .map((entry) => (typeof entry === 'string' ? entry : entry.url))
      .filter((entry) => typeof entry === 'string' && entry.length > 0),
  ),
)

const buildSignature = (items: string[]) => {
  let hash = 0
  for (const item of items) {
    for (let i = 0; i < item.length; i += 1) {
      hash = (hash * 31 + item.charCodeAt(i)) >>> 0
    }
  }
  return hash.toString(16)
}

const PRECACHE_NAME = `${PRECACHE_PREFIX}${buildSignature(manifestUrls)}`

const toAbsoluteUrl = (path: string) => {
  return new URL(path, self.location.origin).toString()
}

const PRECACHE_URLS = Array.from(
  new Set([
    ...manifestUrls.map((item) => toAbsoluteUrl(item)),
    toAbsoluteUrl('/'),
    toAbsoluteUrl('/index.html'),
  ]),
)

self.addEventListener('install', (event) => {
  event.waitUntil(
    (async () => {
      const cache = await caches.open(PRECACHE_NAME)
      await cache.addAll(PRECACHE_URLS)
      await self.skipWaiting()
    })(),
  )
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      const cacheKeys = await caches.keys()
      const outdated = cacheKeys.filter(
        (cacheName) => cacheName.startsWith(PRECACHE_PREFIX) && cacheName !== PRECACHE_NAME,
      )
      await Promise.all(outdated.map((cacheName) => caches.delete(cacheName)))
      await self.clients.claim()
    })(),
  )
})

self.addEventListener('message', (event) => {
  if (event.data?.type === 'SKIP_WAITING') {
    void self.skipWaiting()
  }
})

self.addEventListener('fetch', (event) => {
  const request = event.request
  if (request.method !== 'GET') return

  const url = new URL(request.url)
  if (url.origin !== self.location.origin) return
  if (url.pathname.startsWith('/api/')) return

  if (request.mode === 'navigate') {
    event.respondWith(
      (async () => {
        try {
          const networkResponse = await fetch(request)
          return networkResponse
        } catch {
          const cache = await caches.open(PRECACHE_NAME)
          const fallback = await cache.match(toAbsoluteUrl('/index.html'))
          if (fallback) return fallback
          throw new Error('Navigation request failed and no offline fallback is available.')
        }
      })(),
    )
    return
  }

  const isStaticAsset =
    url.pathname.startsWith('/assets/') ||
    /\.(?:js|mjs|css|png|svg|ico|woff2?|jpg|jpeg|webp|json)$/i.test(url.pathname)

  if (!isStaticAsset) return

  event.respondWith(
    (async () => {
      const cached = (await caches.match(request, { ignoreSearch: true })) || (await caches.match(request))
      if (cached) return cached

      return fetch(request)
    })(),
  )
})
