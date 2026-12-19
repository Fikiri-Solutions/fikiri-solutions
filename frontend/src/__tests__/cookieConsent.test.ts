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
