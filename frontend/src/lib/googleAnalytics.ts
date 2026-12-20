/**
 * Google Analytics 4 (gtag.js).
 * Only loaded after the visitor accepts cookies (see components/CookieConsentBanner.tsx).
 */
const GA_MEASUREMENT_ID = 'G-3W7RFSGXBN'

let started = false

declare global {
  interface Window {
    dataLayer?: unknown[]
    gtag?: (...args: unknown[]) => void
  }
}

export function isGoogleAnalyticsStarted(): boolean {
  return started
}

export function initGoogleAnalytics(): void {
  if (started || typeof document === 'undefined') return
  started = true
  try {
    window.dataLayer = window.dataLayer || []
    window.gtag = function gtag() {
      // gtag.js reads the Arguments object, not an array copy.
      window.dataLayer!.push(arguments)
    }
    window.gtag('js', new Date())
    window.gtag('config', GA_MEASUREMENT_ID)

    const script = document.createElement('script')
    script.async = true
    script.src = `https://www.googletagmanager.com/gtag/js?id=${GA_MEASUREMENT_ID}`
    document.head.appendChild(script)
  } catch {
    // Analytics must never break product UX
  }
}
