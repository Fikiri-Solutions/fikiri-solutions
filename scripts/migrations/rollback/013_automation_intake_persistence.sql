-- Rollback for 013_automation_intake_persistence.sql
-- Does not drop attempt_count: SQLite cannot drop a column portably, and 008
-- receipts remain valid with the additive column left in place.
-- Dropping each table also drops its backend_only_no_api_access policy.

DROP TABLE IF EXISTS automation_lead_contacts;
DROP TABLE IF EXISTS automation_intake_incidents;
DROP TABLE IF EXISTS automation_intake_events;
DROP INDEX IF EXISTS idx_automation_intakes_pending_request;
DROP INDEX IF EXISTS idx_automation_intakes_open_contact;
DROP TABLE IF EXISTS automation_intakes;
