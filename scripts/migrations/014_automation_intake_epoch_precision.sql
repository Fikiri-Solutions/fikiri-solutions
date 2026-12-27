-- Postgres only. 013 stored intake epoch seconds as REAL (float4), which rounds
-- current timestamps by up to about a minute. DOUBLE PRECISION keeps them exact.
-- SQLite REAL is already 8 bytes, so local and test databases need no change.
--
-- Rollback (manual): scripts/migrations/rollback/014_automation_intake_epoch_precision.sql

ALTER TABLE automation_intakes
    ALTER COLUMN created TYPE DOUBLE PRECISION,
    ALTER COLUMN updated TYPE DOUBLE PRECISION,
    ALTER COLUMN expires_at TYPE DOUBLE PRECISION,
    ALTER COLUMN reminder_due TYPE DOUBLE PRECISION;

ALTER TABLE automation_intake_events
    ALTER COLUMN created TYPE DOUBLE PRECISION;
