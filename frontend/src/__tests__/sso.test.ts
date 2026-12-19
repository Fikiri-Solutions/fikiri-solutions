import { describe, expect, it } from 'vitest'
import { enabledSsoProviders, readSsoCodeFromHash, ssoErrorMessage } from '../lib/sso'

describe('sso helpers', () => {
  it('only enables known providers from the build flag', () => {
    expect(enabledSsoProviders(undefined)).toEqual([])
    expect(enabledSsoProviders('google')).toEqual(['google'])
    expect(enabledSsoProviders(' Microsoft , google, github ')).toEqual(['google', 'microsoft'])
  })

  it('reads the one-time code from the fragment only', () => {
    expect(readSsoCodeFromHash('#code=abc123')).toBe('abc123')
    expect(readSsoCodeFromHash('')).toBeNull()
    expect(readSsoCodeFromHash(`#code=${'x'.repeat(201)}`)).toBeNull()
  })

  it('maps error codes to readable messages', () => {
    expect(ssoErrorMessage(null)).toBeNull()
    expect(ssoErrorMessage('sso_no_account')).toMatch(/Create an account/)
    expect(ssoErrorMessage('something_new')).toMatch(/did not complete/)
  })
})
