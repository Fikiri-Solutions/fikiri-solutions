# Regression matrix — scale to actual repo

| Change | Minimum focused checks | Broader tests when applicable |
|---|---|---|
| Legal pages only | route resolves, accurate links/footer, contact details, mobile, accessibility semantics, SEO index rules, no accidental auto-publish | build, link crawler, UI smoke |
| Consent/cookies | no nonessential scripts before valid consent where applicable, persistence/revocation, audit the loaded scripts, regional behavior | browser integration and accessibility |
| Accounts / RBAC | unauthorized/other-tenant denied, role boundary, reset/session behavior | auth suites, API integration, UI flows |
| Form and lead intake | valid/invalid submission, spam controls, error/empty states, no PII in logs | API/UI integration, notifications |
| Payments/webhooks | duplicate/replay, signature verification, out-of-order, refunds where relevant | provider sandbox integration |
| Background jobs | retries, timeouts, dead-letter, idempotency, resumption | queue/worker integration |
| Media | original retained, ACL, expired URLs, processing failures, backup recovery | storage integration |
| DB/schema | compatibility, rollback, isolation, migration dry-run on disposable data | integration suite, backup restore rehearsal |
| Deploy/config | smoke checks, env validation without printing secrets, rollback | staging E2E and monitoring |

Record **before and after**, commands, exit codes, test counts when available, and whether tests genuinely ran. A green build is not functional verification; unavailable test infrastructure is an explicit limitation. Never silently fix unrelated failures.
