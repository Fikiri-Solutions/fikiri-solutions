/**
 * Microsoft Clarity (session replay / heatmaps).
 * Project: Fikiri Solutions — Settings → Overview.
 * Only loaded after the visitor accepts cookies (see components/CookieConsentBanner.tsx).
 */
import Clarity from '@microsoft/clarity'

const CLARITY_PROJECT_ID = 'zg88wpa171'

let started = false

export function isMicrosoftClarityStarted(): boolean {
  return started
}

export function initMicrosoftClarity(): void {
  if (started) return
  started = true
  try {
    Clarity.init(CLARITY_PROJECT_ID)
  } catch {
    // Analytics must never break product UX
  }
}
