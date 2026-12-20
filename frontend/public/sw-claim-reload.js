/* Take control of open tabs as soon as an update activates, without reloading them.
 * Older production builds used injectRegister:'script', which never enabled
 * skipWaiting, so deploys sat in "waiting". Tabs switch to the new build on their
 * next page change (src/lib/appUpdate.ts), not mid-interaction. */
self.addEventListener('activate', (event) => {
  event.waitUntil(self.clients.claim())
})
