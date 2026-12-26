# Interactive intake research — 2026-12-25

Source-level review of the named implementations. This is not a full repository audit, dependency approval, or production benchmark. No framework was installed. Patterns were adapted independently into the existing Fikiri libraries.

## Decisions

| Source | Pinned revision | License | Studied | Decision |
|---|---|---|---|---|
| Rasa SDK `rasa_sdk/forms.py` | `RasaHQ/rasa-sdk` `54b625fa11fa8c165996e1b3ca5e52fe3cad14f3` (2026-12-22) | Apache-2.0 | `required_slots()`, `next_requested_slot()`, `REQUESTED_SLOT`, slot validation | Adapt independently. Do not import Rasa. |
| Windmill suspend/resume | Docs: `https://www.windmill.dev/docs/flows/flow_approval`; local CE `v1.775.2`; upstream `windmill-labs/windmill` `3dd789021b8c57d58f4513199a0b024ddc6d6214` | AGPL / commercial CE terms; review before distribution | Suspend until resume, `get_resume_urls()`, approvalPage vs secret resume/cancel URLs | Reuse Windmill for job execution. Do not expose resume/cancel URLs to customers. Multi-turn intake uses persisted state plus a new execution per event. |
| Temporal approval samples | `temporalio/documentation-sdk-code-examples` `344b42d5faf146c7fe5c8c7f61f67fbb99ff3bbb`; `python-sandbox/design-patterns/approval/approval_workflow.py` | MIT | `wait_condition` with timeout, signal correlation, timeout path | Adapt request identity and deadline handling. Do not add a Temporal server. |
| Temporal Python HITL cookbook | Docs describe `pending_request_id` matching on signals | Docs, not a vendored sample in this pass | Signal accepted only when `request_id` matches the pending request | Adapt: reject unknown or mismatched `pending_request_id`. |
| LangGraph interrupts | `langchain-ai/langgraph` `2d0dc8c66c5b11e74e58dbe7fa01a09b28158d26`; docs `https://docs.langchain.com/oss/python/langgraph/interrupts` | MIT | Checkpoint + `thread_id`, interrupt/resume, node replay | Adapt checkpoint identity and replay-safe side effects. Do not import LangGraph. Existing `execution.py` remains the action ledger. |
| PostgreSQL | `https://www.postgresql.org/docs/current/sql-insert.html` (`ON CONFLICT`), locking docs already in `REFERENCES.md` | PostgreSQL License | Atomic upsert, unique indexes, transactional updates | Reuse natively for production later. Laboratory store remains SQLite with `BEGIN IMMEDIATE` and uniqueness. |

## What already existed

- Automation SDK seven libraries: validation, recovery, execution ledger, watchdog, notifications, restricted AI classification.
- Synthetic `record_id` + `category` contract.
- Windmill lead-intake package that stops on missing name/email and does not continue a conversation.
- Uncommitted laboratory `intake_store.py` / `intake_recovery.py` with missing-field prompts and duplicate event IDs, but no client isolation, pending-request identity, or atomic reply handling.

## Risks retained

- Resume/cancel URLs are bearer capabilities.
- SQLite laboratory persistence is not the production PostgreSQL adapter.
- Deterministic extractors are profile-specific; AI interpretation remains off.
- Live messaging, Windmill deployment, and production schema are out of scope until separately approved.
