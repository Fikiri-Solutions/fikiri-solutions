import { beforeEach, describe, expect, it, vi } from 'vitest'
import {
  COOKIE_CHOICE_EVENT,
  COOKIE_PREFERENCES_EVENT,
  getCookieChoice,
  openCookiePreferences,
  setCookieChoice,
} from '../lib/cookieConsent'

describe('cookie consent', () => {
  beforeEach(() => {
    window.localStorage.clear()
  })

  it('has no choice until the visitor decides', () => {
    expect(getCookieChoice()).toBeNull()
  })

  it('persists accept and reject and notifies listeners', () => {
    const onChoice = vi.fn()
    window.addEventListener(COOKIE_CHOICE_EVENT, onChoice)

    setCookieChoice('rejected')
    expect(getCookieChoice()).toBe('rejected')
    setCookieChoice('accepted')
    expect(getCookieChoice()).toBe('accepted')
    expect(onChoice).toHaveBeenCalledTimes(2)
    expect((onChoice.mock.calls[1][0] as CustomEvent).detail).toBe('accepted')

    window.removeEventListener(COOKIE_CHOICE_EVENT, onChoice)
  })

  it('rejecting removes analytics cookies but keeps other cookies', () => {
    document.cookie = '_ga=GA1.1.123; path=/'
    document.cookie = '_ga_3W7RFSGXBN=GS1.1.456; path=/'
    document.cookie = '_clck=abc; path=/'
    document.cookie = '_clsk=def; path=/'
    document.cookie = 'fikiri_session=keep; path=/'

    setCookieChoice('rejected')

    expect(document.cookie).not.toMatch(/(^|; )(_ga|_ga_3W7RFSGXBN|_clck|_clsk)=/)
    expect(document.cookie).toContain('fikiri_session=keep')
    document.cookie = 'fikiri_session=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/'
  })

  it('ignores unknown stored values', () => {
    window.localStorage.setItem('fikiri_cookie_consent_v1', 'maybe')
    expect(getCookieChoice()).toBeNull()
  })

  it('openCookiePreferences clears the choice and asks the banner to reopen', () => {
    setCookieChoice('accepted')
    const onReopen = vi.fn()
    window.addEventListener(COOKIE_PREFERENCES_EVENT, onReopen)

    openCookiePreferences()

    expect(getCookieChoice()).toBeNull()
    expect(onReopen).toHaveBeenCalledTimes(1)
    window.removeEventListener(COOKIE_PREFERENCES_EVENT, onReopen)
  })
})
