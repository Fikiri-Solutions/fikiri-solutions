# Interactive intake release-candidate hardening — 2026-12-25

Corrective work only. Package versions remain Automation SDK `0.2.0` and Build SDK `0.8.0`.
Live Fikiri traffic, client deployment, outbound messages, schedules, and Windmill triggers remain unapproved.

## Baseline before corrective edits

| Item | Result |
|---|---|
| SDK tests | 51 passed |
| Lead-intake tests | 3 passed |
| Backend collection | 2007/2035 collected, 1 error: leftover `tests/test_chatbot_lead_intelligence.py` (`ChatbotLeadCapture`) |
| Local `lead_intake` flow.yaml | `f749404259da0b56ffe9d9f80b6fba3d4c00c82c6819b2e5414d834da54014a3` |
| Local interactive flow.yaml | `98571cab0db189e7…` |
| Local `handle_event.py` | `deb0e5857328e2d7…` |
| `intake_recovery.py` | `bc06eafb1af37c2f…` |
| `intake_store.py` | `088592a3f44fabb4…` |
| Remote lead flow | `edited_at=2026-12-25T22:17:12.148959Z` |
| Remote interactive flow | `edited_at=2026-12-25T23:20:47.127964Z` |

Known unhardened behavior confirmed at baseline: missing `client_id` defaulted to `synthetic`; replies could continue by contact key; Windmill accepted caller `store_path` and `now`; worker store lived under `/tmp`; duplicate replay could return a stale prompt; lead CRM identity was in-run only.

## Contract applied

- Every intake event requires a server-valid `client_id`. Missing tenant identity fails closed.
- Continuation of an open intake requires the current `pending_request_id`, matching tenant, channel, and contact.
- Windmill `handle_event.main` accepts only `event`. Caller `store_path` and `now` are rejected. Storage path and clock are worker-owned.
- Duplicate `event_id` returns current intake state, `prompt=null`, and no new external action.
- Worker SQLite lives on Docker volume `windmill_intake_lab` at `/var/fikiri/automation_lab`.
- Lead duplicate detection and synthetic CRM upsert use durable email identity on that volume.
- Flask owns two new internal jobs, both disabled unless their own flags are `1`. `FIKIRI_WINDMILL_TRIGGER_ENABLED` is unchanged. Public `POST /api/intake` is not wired.

## After corrective work

| Check | Result |
|---|---|
| SDK tests | 54 passed |
| Focused backend: lead, hardening, intake trigger, normalize trigger, ingress | 34 passed on first focused run; later neighborhood run 54 passed |
| Bundle `--check` | matches canonical SDK modules; sha256 `d94f636cd9e73d9f48553964506ca8e04c5e528709b515441d04b1b6b8b84b0c` |
| `intake_store.py` | unchanged `088592a3f44fabb46300ded9820a89f8518f6ef5cbb54f02c433f1bb4c64dbc7` |
| Local `lead_intake` flow.yaml | unchanged `f749404259da0b56ffe9d9f80b6fba3d4c00c82c6819b2e5414d834da54014a3` |
| Remote lead flow | still `edited_at=2026-12-25T22:17:12.148959Z` |
| Remote interactive flow | `edited_at=2026-12-25T23:50:23.573728Z`; schema is `event` only |
| Schedules / triggers | `[]` / `[]` |
| Official unit gate | blocked at collection by leftover Symbolics test, retained |
| Backend excluding leftover | first run 2 failed / 2021 passed; second run 4 different failed / 2019 passed. Isolated reruns of those files did not implicate the hardening modules. Four webhook/mailbox tests also fail alone and were not edited. |
| Frontend Vitest | 520 passed, 1 failed: `PricingPage.smoke.test.tsx` timeout. Unrelated to this change. Known Toast failures did not appear in this run. |

## Local Windmill lab (`fikiri-dev`, CE v1.775.2)

Worker recreated with volume `fikiri-automation-dev_windmill_intake_lab`. Lab jobs used synthetic data only. Outbound stayed disabled.

| Case | Result |
|---|---|
| Missing `client_id` | `accepted=false`; `reason=client_id required` |
| `store_path` inside event | `untrusted_parameter`; `/tmp/fikiri_review_escape.db` not created |
| Extra flow `store_path`/`now` | ignored by event-only schema; write stayed on `/var/fikiri/automation_lab/interactive_intake.db` |
| Automotive inquiry | `needs_info`; original identity prompt preserved |
| Reply without `pending_request_id` | `missing_pending_request_id`; intake unchanged |
| Cross-client reply | `client_mismatch` |
| Identity reply with pending id | same intake; name/year/make/model collected |
| Service reply | `validated`; `Front bumper repaint`; `owner_estimate_review` |
| Replay of first event after completion | `duplicate_event=true`; `status=validated`; `prompt=null` |
| Worker restart, then reply | pending intake `intake-79c6828b01d8444d` completed |
| Worker recreate | volume retained 3 intakes, 1 lead contact |
| Lead first submit | `crm_action=created`; outbound false |
| Same lead after restart | `duplicate=true`; `crm_action=updated` |

`/tmp/fikiri_lab/interactive_intake.db` was not used.

## Disabled-by-default Fikiri wiring

- `POST /api/internal/automation/jobs/interactive-intake` requires `FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED=1`
- `POST /api/internal/automation/jobs/lead-intake` requires `FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED=1`
- Both reuse `automation_event_receipts`, API key scope `automation:ingress`, and admin audit
- Server overwrites `event.client_id` from `tenant_id`
- Flags remain commented off in `.env.example` and `automation/env.automation-dev.example`
- Normalize-leads switch `FIKIRI_WINDMILL_TRIGGER_ENABLED` is unchanged and remains off

## Outstanding RC verification — 2026-12-25 evening

Independent source inspection plus focused tests. No production persistence rewrite and no live-pilot activation.

### A. Authentication and authorization

| Check | Result | Evidence |
|---|---|---|
| Unauthenticated caller rejected | Pass | `test_intake_endpoints_reject_unauthenticated`: both new jobs return 401 `MISSING_API_KEY` |
| Invalid API key rejected | Pass | `test_intake_endpoints_reject_invalid_api_key`: 401 `INVALID_API_KEY` |
| Authenticated caller without `automation:ingress` rejected | Pass | `test_intake_endpoints_reject_insufficient_scope`: 403 `INSUFFICIENT_SCOPE` |
| Disabled flags cannot start Windmill jobs | Pass | `test_disabled_flags_do_not_start_windmill_jobs`: 503 and `run_flow` call count 0 |
| `event.client_id` must match `tenant_id` | Pass | `test_interactive_intake_rejects_client_id_mismatch`: 400 `CLIENT_MISMATCH` |
| Tenant identity from trusted application context | Fail | API keys already carry `tenant_id`, but `IngressPrincipal` drops it. Intake routes take `tenant_id` from the request body. `test_request_tenant_id_is_not_bound_to_api_key_tenant` shows a key for `client-a` can dispatch `client-b`. |
| Unauthorized workflow execution | Partial | Flask jobs are gated. Direct Windmill workspace execution of the lab flows is not gated by the Flask flags. |
| Appropriately scoped Windmill credentials | Fail for production | Dispatch uses workspace token `WINDMILL_DEV_TOKEN` / `WINDMILL_TOKEN`. No intake-only Windmill credential exists. |

Focused verification run: `tests/test_automation_intake_trigger.py`, `tests/test_lead_management_intake.py`, `tests/test_interactive_intake_hardening.py`, `tests/test_automation_windmill_trigger.py` → 31 passed.

### B. Tenant-scoped CRM identity

Requirement: identity should be `client_id + normalized_email`.

Current lead store identity is `normalized_email` only:

- `contacts.email TEXT NOT NULL UNIQUE`
- lookup `WHERE email=?`
- lead scripts and `lead_intake` flow have no `client_id` / `tenant_id`
- Flask lead trigger records `tenant_id` on the receipt, then sends Windmill only `{"lead": ...}`

Probe: Client A creates `jordan@example.com`; Client B with the same email is treated as duplicate and updates the same contact id, replacing name/company. `test_same_email_without_client_id_updates_the_existing_contact` records that current behavior.

This is a confirmed defect for multi-client use. It is acceptable only while the store remains a single synthetic laboratory tenant.

### C. Production-equivalent persistence

| Capability | Status |
|---|---|
| Survives worker restart | Verified earlier |
| Survives container recreation | Verified earlier |
| Production-equivalent database | Not demonstrated. Intake and lead state remain worker SQLite on Docker volume `windmill_intake_lab`. No Fikiri Postgres intake tables exist. |
| Multi-worker concurrency | Not demonstrated. Compose still defines one `windmill_worker`. |
| Database restoration | Not demonstrated. |

Fikiri receipts use `db_optimizer` and can run on production Postgres. That does not make the Windmill SQLite files production persistence.

### D. Reliable trigger dispatch

`automation_event_receipts` insert-first claim is in place. Duplicate completed trigger ids do not re-run (`test_interactive_intake_duplicate_does_not_rerun`).

Lost-ack scenario:

1. Flask claims the receipt as `processing`.
2. `run_flow` raises, including timeout/`WINDMILL_UNREACHABLE`, whether or not Windmill accepted the job.
3. Receipt is marked `failed`.
4. Retry with the same `trigger_id` returns duplicate `failed` / `PREVIOUSLY_FAILED` and does not call Windmill again (`test_failed_dispatch_retry_does_not_reenqueue`).

This avoids a second dispatch after an uncertain failure, so it does not create duplicate business effects on retry. It also permanently suppresses an event that Windmill never received. There is no reconciliation against a Windmill job id when the HTTP response is lost. That recovery gap remains open.

### E. Regression baseline comparison

| Failure | Files vs HEAD | Baseline comparison |
|---|---|---|
| Four webhook/mailbox tests | `tests/test_webhook_intake_service.py`, `tests/test_mailbox_reply_analysis.py`, `core/webhook_intake_service.py` have empty diff vs HEAD | Same 4 failures reproduce on those unmodified files: 4 failed, 5 passed |
| `PricingPage.smoke.test.tsx` timeout | Test file is untracked. `frontend/src/pages/PricingPage.tsx` is already dirty vs HEAD from unrelated work | Current dirty page: 1 timeout, 1 pass. Unmodified HEAD page: 2 failed. Hardening did not edit these frontend files. |

Official backend collection remains blocked by the retained leftover Symbolics test.

## Not done at independent verification

- Bind intake `tenant_id` to API-key / application tenant context
- Tenant-scope synthetic CRM identity as `client_id + normalized_email`
- Production Postgres intake persistence, multi-worker proof, and restore proof
- Dispatch reconciliation for lost Windmill acknowledgements
- Owner review and approval for live Fikiri traffic
- Public consultation intake dispatch
- Production triggers, schedules, or outbound delivery
- SDK version bumps
- Commit or production deploy

## Authorized four-item corrective pass — 2026-12-25

Scope stayed inside the existing release candidate. SDK versions remain `0.2.0` / `0.8.0`. Intake flags remain commented off. Schedules `0`, triggers `0`. No live Fikiri traffic, client deploy, or outbound send.

### A. Tenant authorization

`IngressPrincipal` now carries `tenant_id` from the authenticated API key. Intake jobs require that tenant. Body `tenant_id` or payload `client_id` may be omitted or must match; a conflict is `TENANT_MISMATCH` and does not call Windmill. A key with no tenant is `TENANT_REQUIRED`. No cross-tenant admin path was added. Windmill CE tokens remain workspace-scoped; no new restricted-token env var was invented. Privileged manual runs in `fikiri-dev` remain possible and still do not enable the Flask flags.

### B. Tenant-scoped CRM identity

Laboratory and application contacts use `UNIQUE (client_id, normalized_email)`. Lookups, updates, duplicate checks, and lead-flow dispatch include the trusted tenant. Legacy email-only laboratory rows are renamed to `contacts_unowned` and are not assigned to a business. The previous overwrite demonstration is now `test_same_email_is_isolated_across_clients`.

Remote lead-flow preview on `fikiri-dev`:

- Client A `jordan@example.com` → created
- Client B same email → created
- Client A again → updated
- Worker volume contacts: two rows, `client-a` / `client-b`; one unowned legacy row preserved

### C. Production-equivalent persistence

Additive migration `scripts/migrations/013_automation_intake_persistence.sql` creates `automation_intakes`, `automation_intake_events`, `automation_intake_incidents`, and `automation_lead_contacts` through `db_optimizer`. SQLite remains the laboratory adapter. Flask intake persists canonical state before Windmill dispatch.

Evidence:

- SQLite tests: tenant uniqueness, competing threads, duplicate intake event, interrupted receipt recovery, file backup/restore of contact + intake + receipt
- Ephemeral local Postgres 16 on `127.0.0.1:55432` (not Windmill Postgres, not the unrelated `egas-auto-body` database): durable contacts/intakes/receipts, threaded and multiprocess competing updates, `pg_dump` restore, stale `processing` → `unknown` with contact retained
- Production `DATABASE_URL` was not used. Migration `013` is not applied to hosted Supabase in this pass.

### D. Reliable Windmill dispatch

Receipt states: accepted → record job id and complete; timeout/unreachable/5xx/lost ack → `unknown` + review, no automatic retry; proven 4xx/config failure → bounded retry (`attempt_count` max 2) then stop. Unknown duplicates return 409 and do not re-dispatch. Business writes are idempotent by tenant + event/email, so a lost acknowledgement does not create a second contact. Windmill CE still cannot prove whether a timed-out submission was accepted; that case stays `unknown` for review.

### Acceptance tests

| Test | Result |
|---|---|
| Client A API key requests Client B execution | Rejected `TENANT_MISMATCH`; `run_flow` not called |
| Client A and Client B identical emails | Two isolated contacts |
| Duplicate event within Client A | No second intake; duplicate replay `prompt=null` |
| API key lacks necessary scope | 403 `INSUFFICIENT_SCOPE` |
| Feature flag disabled | 503; `run_flow` not called |
| Multiple workers competing updates | One contact id per tenant |
| Worker interrupted during processing | Stale receipt → `unknown`; contact retained |
| Database backup restored | Intake, contact, and receipt recovered on SQLite and Postgres |
| Windmill rejects before accepting job | One bounded retry, then failed duplicate |
| Windmill accept with lost acknowledgement | Receipt `unknown`; no second dispatch |
| Existing lead-intake baseline | Success path still completes; outbound remains false |
| Outbound communication disabled | Preview and unit paths report zero external messages |

Focused neighborhood: 50 passed. SDK suite: 54 passed. Bundle `--check` sha256 `849f2d3d3b0ac2be9242cf555af1bc59e50df98aebe8e73c155f482bca701f7e`. Lead flow hash `bf5f7bb454a0c3c4de241e3e7aadf065fc9172401243d5964755f06aa3af963c`. Remote lead flow `edited_at=2026-12-26T00:12:27.425992Z`. Interactive flow yaml unchanged, `edited_at=2026-12-25T23:50:23.573728Z`. Interactive script updated for tenant-scoped event identity.

### Regression distinction

Official unit gate still fails collection on leftover `tests/test_chatbot_lead_intelligence.py`. With that file ignored: 2025 passed, 14 failed, 3 skipped. The four webhook/mailbox failures remain on files identical to HEAD. Ten `tests/test_public_intake_e2e_adversarial.py` failures are `429 RATE_LIMIT_EXCEEDED` with `retry_after` about 3200s; that public form path was not edited. Frontend Vitest was not rerun; PricingPage dirty work remains untouched. This does not mean the complete repository regression gate passes.

## Still not authorized

- Owner review and approval for live Fikiri traffic
- Public consultation intake dispatch
- Production triggers, schedules, or outbound delivery
- Hosted Supabase apply of migration `013`
- SDK version bumps
- Commit or production deploy

## Rollback

Apply `scripts/migrations/rollback/013_automation_intake_persistence.sql`, restore the previous Windmill lead scripts/flow and interactive `handle_event.py`, and leave the intake flags unset. Receipt `unknown` rows can remain; they do not dispatch.
