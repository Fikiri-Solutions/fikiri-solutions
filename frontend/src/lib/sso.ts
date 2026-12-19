export type SsoProvider = 'google' | 'microsoft'

const ALL_PROVIDERS: SsoProvider[] = ['google', 'microsoft']

export const SSO_PROVIDER_LABELS: Record<SsoProvider, string> = {
  google: 'Google',
  microsoft: 'Microsoft',
}

/** Providers enabled at build time via VITE_SSO_PROVIDERS (must match backend FIKIRI_SSO_PROVIDERS). */
export function enabledSsoProviders(raw: string | undefined = import.meta.env.VITE_SSO_PROVIDERS): SsoProvider[] {
  const requested = new Set(
    String(raw || '')
      .split(',')
      .map((p) => p.trim().toLowerCase())
      .filter(Boolean),
  )
  return ALL_PROVIDERS.filter((p) => requested.has(p))
}

const SSO_ERROR_MESSAGES: Record<string, string> = {
  sso_cancelled: 'Sign-in was cancelled.',
  sso_no_account: 'No Fikiri account uses that email yet. Create an account first.',
  sso_link_requires_password:
    'An account with this email already exists. Sign in with your password, or verify your email, before using this sign-in option.',
  sso_account_disabled: 'This account is disabled. Contact support if you think this is a mistake.',
  sso_email_missing: 'Your account did not share an email address. Use email and password instead.',
  sso_disabled: 'This sign-in option is not available right now.',
  sso_terms_required: 'Please agree to the Terms of Service and Privacy Policy first.',
}

export function ssoErrorMessage(code: string | null): string | null {
  if (!code) return null
  return SSO_ERROR_MESSAGES[code] ?? 'Sign-in did not complete. Please try again.'
}

/** Reads the one-time code from "#code=..." (fragment keeps it out of server logs). */
export function readSsoCodeFromHash(hash: string): string | null {
  const code = new URLSearchParams(hash.replace(/^#/, '')).get('code')
  return code && code.length <= 200 ? code : null
}
