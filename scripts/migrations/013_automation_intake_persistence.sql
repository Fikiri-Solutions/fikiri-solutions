-- Additive: tenant-scoped automation intake and lead-contact persistence.
-- Apply via psql / Supabase SQL editor against Postgres.
-- SQLite tests apply the same DDL through db_optimizer (BIGSERIAL → AUTOINCREMENT).
--
-- CRM identity: UNIQUE (client_id, email)
-- Intake event identity: PRIMARY KEY (client_id, event_id)
-- Unowned laboratory rows are not created here and must not be assigned a tenant.
--
-- Rollback (manual): scripts/migrations/rollback/013_automation_intake_persistence.sql

CREATE TABLE IF NOT EXISTS automation_intakes (
    id TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    profile_id TEXT NOT NULL,
    profile_version INTEGER NOT NULL DEFAULT 1,
    channel TEXT NOT NULL,
    contact_key TEXT NOT NULL,
    status TEXT NOT NULL,
    collected TEXT NOT NULL,
    asked TEXT NOT NULL,
    pending_request_id TEXT,
    record_version INTEGER NOT NULL DEFAULT 1,
    created REAL NOT NULL,
    updated REAL NOT NULL,
    expires_at REAL NOT NULL,
    reminder_due REAL NOT NULL,
    reminder_recorded INTEGER NOT NULL DEFAULT 0
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_automation_intakes_open_contact
    ON automation_intakes (client_id, channel, contact_key)
    WHERE status = 'needs_info';

CREATE INDEX IF NOT EXISTS idx_automation_intakes_pending_request
    ON automation_intakes (client_id, pending_request_id);

CREATE TABLE IF NOT EXISTS automation_intake_events (
    client_id TEXT NOT NULL,
    event_id TEXT NOT NULL,
    intake_id TEXT NOT NULL,
    result TEXT NOT NULL,
    created REAL NOT NULL,
    PRIMARY KEY (client_id, event_id)
);

CREATE TABLE IF NOT EXISTS automation_intake_incidents (
    id TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    intake_id TEXT NOT NULL,
    reason TEXT NOT NULL,
    acknowledged INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS automation_lead_contacts (
    id TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    email TEXT NOT NULL,
    payload TEXT NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (client_id, email)
);

CREATE INDEX IF NOT EXISTS idx_automation_lead_contacts_client
    ON automation_lead_contacts (client_id);

ALTER TABLE automation_event_receipts
    ADD COLUMN attempt_count INTEGER NOT NULL DEFAULT 1;

-- POSTGRES ONLY BELOW: backend-only tables, same deny-all API policy as user_identities.
-- Flask connects through DATABASE_URL and bypasses RLS; anon/authenticated get nothing.
ALTER TABLE public.automation_intakes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.automation_intake_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.automation_intake_incidents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.automation_lead_contacts ENABLE ROW LEVEL SECURITY;

DO $$
DECLARE
  t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'automation_intakes',
    'automation_intake_events',
    'automation_intake_incidents',
    'automation_lead_contacts'
  ]
  LOOP
    IF NOT EXISTS (
      SELECT 1 FROM pg_policies p
      WHERE p.schemaname = 'public'
        AND p.tablename = t
        AND p.policyname = 'backend_only_no_api_access'
    ) THEN
      EXECUTE format(
        'CREATE POLICY backend_only_no_api_access ON public.%I '
        'FOR ALL TO anon, authenticated USING (false) WITH CHECK (false)',
        t
      );
    END IF;
  END LOOP;
END $$;
