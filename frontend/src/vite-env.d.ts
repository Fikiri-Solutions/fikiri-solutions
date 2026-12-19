/// <reference types="vite/client" />
/// <reference types="vite-plugin-pwa/client" />

interface ImportMetaEnv {
  readonly VITE_API_URL: string
  /** Set to "true" at build time to allow Socket.IO (also requires realTimeUpdates in config). */
  readonly VITE_ENABLE_WEBSOCKET?: string
  readonly VITE_SUPABASE_URL?: string
  readonly VITE_SUPABASE_ANON_KEY?: string
  /** Comma list of sign-in providers to show ("google,microsoft"). Must match backend FIKIRI_SSO_PROVIDERS. */
  readonly VITE_SSO_PROVIDERS?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
