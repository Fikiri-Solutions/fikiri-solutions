import React, { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { RadiantLayout } from '../components/radiant'
import { useAuth } from '../contexts/AuthContext'
import { readSsoCodeFromHash } from '../lib/sso'

/** Landing page after Google/Microsoft sign-in; trades the one-time code for a session. */
export const SsoCallback: React.FC = () => {
  const { completeSsoLogin } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState<string | null>(null)
  // The code is single-use; React StrictMode runs effects twice in development.
  const started = useRef(false)

  useEffect(() => {
    if (started.current) return
    started.current = true

    const code = readSsoCodeFromHash(window.location.hash)
    window.history.replaceState(null, '', window.location.pathname)
    if (!code) {
      setError('This sign-in link is missing or invalid. Please try again.')
      return
    }

    void completeSsoLogin(code).then((result) => {
      if (!result.success || !result.user) {
        setError(result.error || 'Sign-in did not complete. Please try again.')
        return
      }
      navigate(result.user.onboarding_completed ? '/dashboard' : '/onboarding', { replace: true })
    })
  }, [completeSsoLogin, navigate])

  return (
    <RadiantLayout showFooterCta={false} backdropIntensity="subtle">
      <div id="main-content" className="flex min-h-[50vh] items-center justify-center px-4 py-16">
        <div className="w-full max-w-md rounded-3xl bg-white p-8 text-center shadow-2xl">
          {error ? (
            <>
              <p className="mb-6 text-sm text-red-700" role="alert">
                {error}
              </p>
              <Link
                to="/login"
                className="inline-flex min-h-[44px] items-center justify-center rounded-xl bg-brand-primary px-5 py-2 text-sm font-medium text-white hover:bg-fikiri-400"
              >
                Back to sign in
              </Link>
            </>
          ) : (
            <div className="flex items-center justify-center gap-3 text-stone-700" role="status">
              <div className="h-5 w-5 animate-spin rounded-full border-b-2 border-brand-primary" aria-hidden />
              <span className="text-sm">Signing you in…</span>
            </div>
          )}
        </div>
      </div>
    </RadiantLayout>
  )
}

export default SsoCallback
