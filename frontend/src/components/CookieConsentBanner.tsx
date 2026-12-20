import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  COOKIE_CHOICE_EVENT,
  COOKIE_PREFERENCES_EVENT,
  getCookieChoice,
  setCookieChoice,
  type CookieChoice,
} from '../lib/cookieConsent'
import { isGoogleAnalyticsStarted } from '../lib/googleAnalytics'
import { isMicrosoftClarityStarted } from '../lib/microsoftClarity'

/**
 * Asks before optional analytics (Microsoft Clarity session replay, Google Analytics) runs.
 * Accept and Reject have equal weight. Essential sign-in cookies are not affected.
 */
export function CookieConsentBanner() {
  const [visible, setVisible] = useState(() => getCookieChoice() === null)

  useEffect(() => {
    const reopen = () => setVisible(true)
    window.addEventListener(COOKIE_PREFERENCES_EVENT, reopen)
    return () => window.removeEventListener(COOKIE_PREFERENCES_EVENT, reopen)
  }, [])

  if (!visible) return null

  const choose = (choice: CookieChoice) => {
    // Clarity and GA cannot be unloaded in-page. If either already ran this visit, reload so it stops.
    const needsReload =
      choice === 'rejected' && (isMicrosoftClarityStarted() || isGoogleAnalyticsStarted())
    setCookieChoice(choice)
    setVisible(false)
    if (needsReload) window.location.reload()
  }

  return (
    <section
      aria-label="Cookie choices"
      className="fixed inset-x-0 bottom-0 z-[60] border-t border-gray-700 bg-gray-900 px-4 pt-4 pb-[calc(1rem+env(safe-area-inset-bottom))] text-white shadow-2xl"
    >
      <div className="mx-auto flex max-w-4xl flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <p className="text-sm leading-relaxed text-gray-300">
          We use Microsoft Clarity (session replays and heatmaps) and Google Analytics (usage statistics) to
          improve the site. They load only if you accept. Essential sign-in cookies are used either way. See our{' '}
          <Link to="/privacy" className="text-brand-primary underline hover:text-white">
            Privacy Policy
          </Link>
          .
        </p>
        <div className="flex shrink-0 gap-3">
          <button
            type="button"
            onClick={() => choose('rejected')}
            className="min-h-[44px] flex-1 rounded-lg border border-gray-500 px-5 py-2 text-sm font-medium text-white hover:bg-gray-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-primary sm:flex-none"
          >
            Reject
          </button>
          <button
            type="button"
            onClick={() => choose('accepted')}
            className="min-h-[44px] flex-1 rounded-lg bg-brand-primary px-5 py-2 text-sm font-medium text-white hover:opacity-90 focus:outline-none focus-visible:ring-2 focus-visible:ring-white sm:flex-none"
          >
            Accept
          </button>
        </div>
      </div>
    </section>
  )
}

export default CookieConsentBanner
