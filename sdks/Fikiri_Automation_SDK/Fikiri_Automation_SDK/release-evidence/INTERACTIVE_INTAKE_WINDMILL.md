# Interactive intake Windmill validation — 2026-12-25

Workspace: `fikiri-dev` on local Windmill CE `v1.775.2`.
Flow: `f/interactive_intake/interactive_intake`
Script: `f/interactive_intake/handle_event`
Store: `/tmp/fikiri_lab/interactive_intake_validation.db` on the worker
Package version remains `0.2.0`. Production activation remains unapproved.

Windmill CE 1.775.2 does not resolve sibling Python script imports, so the deployed script bundles the existing intake store, recovery logic, and approved profiles. The seven SDK libraries were not rewritten.

## Deploy

Scoped `wmill sync push --includes f/interactive_intake/**` added only:

- folder `interactive_intake`
- script `f/interactive_intake/handle_event`
- flow `f/interactive_intake/interactive_intake`

`f/lead_management/lead_intake` remained `edited_at=2026-12-25T22:17:12.148959Z` with value sha256 `2ed36b33957b4b596e77307b15c4ae77b88bc52349636fc180d742188791c850`.

No schedules or triggers were created.

## Deployed flow jobs

| Step | Job ID | Result |
|---|---|---|
| Incomplete inquiry | `01a2af81-e9c6-6398-d9b6-810caae5608d` | `needs_info`; prompt recorded; `prompt_sent=false` |
| Identity reply | `01a2af81-ec64-af6c-04d4-6f4b28679e89` | same `intake_id`; correlated by `pending_request_id`; collected name/year/make/model |
| Service reply | `01a2af81-ee8d-bebe-bd69-75013cbe394a` | `validated`; `requested_service=Front bumper repaint`; `next_action=owner_estimate_review` |
| Duplicate reply | `01a2af81-f0d6-8cbf-ad4f-6f47271b7c2c` | `duplicate_event=true`; original intake unchanged |
| Cross-client open | `01a2af81-f31c-63f5-3735-8866ced85fb6` | client-a `needs_info` for email |
| Cross-client reject | `01a2af81-f566-23e4-1651-b6b80e05f5a1` | `accepted=false`; `reason=client_mismatch`; email not stored |
| Baseline lead intake | `01a2af81-f81d-162b-5904-a92a1aa09257` | original flow still completes; outbound still disabled |

All interactive-intake results had `external_messages_sent=false`, `prompt_sent=false`, `production_approved=false`.

## Durable worker state

SQLite contained 2 intakes and 5 event receipts:

- `intake-32b77f7abce74c8c` / `client-a` / `validated` / Jordan / 2018 Hyundai Sonata / Front bumper repaint
- `intake-57eef86c3f564888` / `client-a` / `needs_info` / collected name only / asked email

Raw step results: `INTERACTIVE_INTAKE_WINDMILL.json`.

## Not covered by this milestone

- Production PostgreSQL persistence
- Application authentication
- Live SMS, email, or voice
- Broader SDK release approval
- Full backend collection gate, still blocked by untracked `tests/test_chatbot_lead_intelligence.py`
