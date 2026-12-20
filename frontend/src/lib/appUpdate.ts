/**
 * Applies a new deploy without interrupting the visitor.
 *
 * A new service worker activates silently. The page switches to the new build on the
 * visitor's next in-app navigation (a full load of the URL they were already going to).
 * Old hashed chunks are gone after a deploy (404), so a failed lazy import also reloads,
 * once per window, to avoid a loop if a chunk is genuinely missing.
 */
const RELOAD_GUARD_KEY = 'fikiri_stale_chunk_reload_at'
const RELOAD_GUARD_MS = 10_000

let updateReady = false

export function markAppUpdateReady(): void {
  updateReady = true
}

export function isAppUpdateReady(): boolean {
  return updateReady
}

/** Reloads unless this tab already did so in the last few seconds. Returns whether it reloaded. */
export function reloadForStaleBuild(now: number = Date.now()): boolean {
  try {
    const last = Number(window.sessionStorage.getItem(RELOAD_GUARD_KEY) || 0)
    if (now - last < RELOAD_GUARD_MS) return false
    window.sessionStorage.setItem(RELOAD_GUARD_KEY, String(now))
  } catch {
    // sessionStorage blocked: reload anyway; the browser will load the current build.
  }
  window.location.reload()
  return true
}

/** Production only: call once at startup, before the service worker registers. */
export function watchForAppUpdates(): void {
  if (!('serviceWorker' in navigator)) return
  // First visit: the first worker claiming the page is not an update.
  const hadController = Boolean(navigator.serviceWorker.controller)
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (hadController) markAppUpdateReady()
  })
  window.addEventListener('vite:preloadError', (event) => {
    if (reloadForStaleBuild()) event.preventDefault()
  })
}
