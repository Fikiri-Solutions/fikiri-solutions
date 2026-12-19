# Recent project observations (newest relevant evidence takes priority)
These are experience-derived knowledge from prior chats; do not assume access to production repository or acceptance criteria. Details may differ after later edits.

## Education-Wise (Oct 27 2026) — HISTORICAL_REPORTED handoff / DESIGN_ONLY until tests inspected
- Phase 1: website and core CRM, thin vertical slices, role-aware dashboards for owner/admin, tutor, student, parent; parent sees own family, tutor assigned students only, owner controls conversion.
- PostgreSQL portability, env-driven configuration, migrations and backup verification; avoid tying business logic to hosting vendor.
- Proposed acceptance sequence: public inquiry -> validated lead -> CRM; owner conversion; role isolation; messages, files, sessions, payment visibility; denied unauthorized access; typed, linted, integrated and E2E tested. Treat as *test plan*, not evidence of execution.
- Phase 2 features (assessment bank, advanced scheduling, recurring payments, payroll, omnichannel, AI) are out of scope unless separately approved.

## Fikiri CRM (2026) — mixed historical reports; distinguish case by case
- Durable background queues; dedupe incoming webhooks; per-tenant gates and secure health summaries; consolidate provider calls through one adapter; disabled features must show honest unavailable states.
- A reported demo gating pass 9/9 is historical only; never infer other endpoints pass. CRM pagination must preserve drag/drop, filters and existing CRUD.
- A landing-page change replacing invented testimonials with genuine client references was reported to pass 4/4 tests + build, with unrelated typecheck issues noted. Verify client approval for current use.

## SymbolicsTech (2026) — HISTORICAL_REPORTED, test outputs described
- Rules-first CSI/matcher/planner/responder; stable lead distinctions captured vs qualified; optional LLM through controlled router, not direct calls in route files.
- Reported 67-, 72-test passes at separate stages; no conclusion about present main branch. Persist transcripts and summaries; keep API contract and v1 compatibility.
- Email required for CRM lead; business/company required for qualification or explicitly incomplete. Do not conflate captured lead with qualified lead.

## ColorScalez (2026) — design/implementation history
- Preserve original upload; separate analysis PNG and WebP preview/thumbnail; private object storage with signed URLs, processing states; shop scoping.
- Match and toner logic should be deterministic and explainable; natural sunlight and fading are domain-specific controls. Never assume OEM formula-equivalence.
- Current priority described: backend customer/vehicle flow, production R2, labels, similar-job feedback, offline QA; not independently verified shipped.

## FMBSAC (2026) — proposal, not completed migration
- Historical media requires source IDs, manifest, checksum, dedupe, job/customer linkage, staged 50–100 record pilot, reconciliation report, verified restoration, role-limited access. Do not claim ServiceTitan import feasibility before API/export verification.

## Steertown / Tax Wise (2026) — consulting-first constraints
- Confirm existing vendor and API permissions; do not invent availability. Quote workflow should be small, event-driven, and client-owned.
- For regulated tax records, prefer existing specialized system of record rather than duplicating SSNs, tax forms or payment instruments into generic CRM.

## General frontend design lessons
- Inspect reference products for spacing, hierarchy and interaction without copying protected assets. Avoid generic visual tropes and bright palette overload; use approved brand colors, genuine logo/assets and clear accessibility contrast. Motion should have a purpose and reduced-motion path.
