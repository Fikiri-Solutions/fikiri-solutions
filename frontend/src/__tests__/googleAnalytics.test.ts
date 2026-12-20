import { describe, expect, it } from 'vitest'
import { initGoogleAnalytics, isGoogleAnalyticsStarted } from '../lib/googleAnalytics'

describe('googleAnalytics', () => {
  it('does nothing until initialized, then injects gtag.js exactly once', () => {
    const gaScripts = () =>
      document.querySelectorAll('script[src^="https://www.googletagmanager.com/gtag/js"]')

    expect(isGoogleAnalyticsStarted()).toBe(false)
    expect(gaScripts()).toHaveLength(0)

    initGoogleAnalytics()
    initGoogleAnalytics()

    expect(isGoogleAnalyticsStarted()).toBe(true)
    expect(gaScripts()).toHaveLength(1)
    expect((gaScripts()[0] as HTMLScriptElement).src).toContain('id=G-3W7RFSGXBN')
    expect(typeof window.gtag).toBe('function')
    expect(window.dataLayer?.length).toBe(2)
  })
})
