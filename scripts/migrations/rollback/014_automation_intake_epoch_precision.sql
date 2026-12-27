-- Rollback for 014_automation_intake_epoch_precision.sql
-- Narrowing back to REAL rounds stored timestamps again.

ALTER TABLE automation_intakes
    ALTER COLUMN created TYPE REAL,
    ALTER COLUMN updated TYPE REAL,
    ALTER COLUMN expires_at TYPE REAL,
    ALTER COLUMN reminder_due TYPE REAL;

ALTER TABLE automation_intake_events
    ALTER COLUMN created TYPE REAL;
