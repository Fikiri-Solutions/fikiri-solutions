-- Rollback 012_user_identities (destructive: removes Google/Microsoft sign-in links).
-- Unset FIKIRI_SSO_PROVIDERS first so no new rows are written.
DROP POLICY IF EXISTS backend_only_no_api_access ON public.user_identities;
DROP INDEX IF EXISTS idx_user_identities_user_id;
DROP INDEX IF EXISTS idx_user_identities_provider_subject;
DROP TABLE IF EXISTS user_identities;
