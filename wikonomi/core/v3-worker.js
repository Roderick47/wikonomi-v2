// The Django view supplies only fingerprinted public assets and anonymous offline HTML.
self.addEventListener('install', event => {
  event.waitUntil(caches.open(version).then(cache => cache.addAll(build.assets)))
})
self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    const keys = await caches.keys()
    await Promise.all(keys.filter(k => k.startsWith('wk-v3-') && k !== version).map(k => caches.delete(k)))
    await self.clients.claim()
  })())
})
self.addEventListener('fetch', event => {
  const req = event.request
  const url = new URL(req.url)
  if (req.method !== 'GET' || url.origin !== self.location.origin) return
  if (req.mode === 'navigate' && url.pathname === '/v3/') {
    event.respondWith(fetch(req).catch(() => new Response(build.html, {
      headers: {'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store'}
    })))
  } else if (build.assets.includes(url.pathname)) {
    event.respondWith(caches.open(version).then(async cache => (await cache.match(req)) || fetch(req)))
  }
})
self.addEventListener('push', event => {
  event.waitUntil(self.registration.showNotification('Wikonomi', {
    body: 'You have updates. Open Wikonomi to review them.',
    icon: '/v3/icon-192.png', tag: 'wikonomi-updates'
  }))
})
self.addEventListener('notificationclick', event => {
  event.notification.close()
  event.waitUntil(self.clients.openWindow('/v3/#/notifications'))
})
