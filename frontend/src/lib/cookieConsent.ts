/**
 * Cookie consent for optional analytics/session replay (Microsoft Clarity, Google Analytics).
 * Stores only the visitor's choice (accepted | rejected) in localStorage. No tokens or personal data.
 */

export type CookieChoice = 'accepted' | 'rejected'

const STORAGE_KEY = 'fikiri_cookie_consent_v1'

/** Fired when the visitor records a choice. Detail: CookieChoice. */
export const COOKIE_CHOICE_EVENT = 'fikiri:cookie-choice'
/** Fired to re-open the banner (e.g. from Privacy Policy "Cookie preferences"). */
export const COOKIE_PREFERENCES_EVENT = 'fikiri:cookie-preferences'

export function getCookieChoice(): CookieChoice | null {
  try {
    const value = window.localStorage.getItem(STORAGE_KEY)
    return value === 'accepted' || value === 'rejected' ? value : null
  } catch {
    return null
  }
}

export function setCookieChoice(choice: CookieChoice): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, choice)
  } catch {
    // Storage blocked: the banner will show again on the next visit, which is the safe default.
  }
  window.dispatchEvent(new CustomEvent<CookieChoice>(COOKIE_CHOICE_EVENT, { detail: choice }))
}

export function openCookiePreferences(): void {
  try {
    window.localStorage.removeItem(STORAGE_KEY)
  } catch {
    // Ignore; the event below still re-opens the banner for this page view.
  }
  window.dispatchEvent(new Event(COOKIE_PREFERENCES_EVENT))
}
