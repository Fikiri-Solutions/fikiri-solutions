-- Additive: Google / Microsoft sign-in links (core/sso_auth.py).
-- One row per provider account; provider_subject is the provider's stable user id.
-- Backend-only table: RLS on, no anon/authenticated access (same model as 004/006).
-- Rollback: scripts/migrations/rollback/012_user_identities.sql

CREATE TABLE IF NOT EXISTS user_identities (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    provider TEXT NOT NULL,
    provider_subject TEXT NOT NULL,
    email TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login_at TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_user_identities_provider_subject
    ON user_identities (provider, provider_subject);

CREATE INDEX IF NOT EXISTS idx_user_identities_user_id
    ON user_identities (user_id);

ALTER TABLE public.user_identities ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_policies
    WHERE schemaname = 'public' AND tablename = 'user_identities'
  ) THEN
    CREATE POLICY backend_only_no_api_access ON public.user_identities
      FOR ALL TO anon, authenticated USING (false) WITH CHECK (false);
  END IF;
END $$;
