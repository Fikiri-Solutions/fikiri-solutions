# Fikiri Automation SDK v0.2.0 — executable laboratory candidate
Independent Python package, seven modules, Windmill-first design. Not certified or production ready. No live providers, customer data, or deployment. Python 3.11+ standard library only; setuptools is build dependency. Run from root: `PYTHONPATH=src python -m fikiri_automation.lab`; `PYTHONPATH=src python -m fikiri_automation.cli resolve examples/automation.json`; `python -m pytest -q` (pytest must already be installed).

## Architecture and adoption
Build SDK owns UI/domain/API/database security and transactional source outbox; this package owns orchestration-side business contracts. Native Windmill owns jobs/schedules/workers. Identify project and runtime edition/license; map requirements per workflow; inspect existing equivalents; resolve; approve plan; implement only missing modules; validate; deploy in isolated staging; reconcile and monitor. CLI scan/resolve/audit/plan are conservative read-only prototypes, not full behavioral scanning or automatic adoption. Never treat selection as evidence. No automatic deployment or upgrade command supplied.

## Seven libraries
- integrations: typed provider boundary and durable synthetic external system. Real adapters need independent provider-specific approval; no universal idempotency promise.
- validation: strict payload contract, semantic postcondition and identity digest.
- recovery: bounded persistent write attempts, jitter, deadline, unknown-outcome reconciliation.
- execution: SQLite reference ledger, atomic claims, durable intent and incident records. Isolated single-tenant laboratory only; PostgreSQL production adapter and multi-host testing required.
- watchdog: bounded pending-work scan sharing the original claim/budget. Independent heartbeat and originating-system ingestion reconciliation remain deployment requirements.
- notifications: durable deduplicated incident listing and acknowledgment; no delivery adapter or authentication layer yet.
- ai: opt-in restricted synthetic classification with allowlist and output enum. No external LLM, token metering, semantic evaluation or tool access. Not safe to approve arbitrary callables without review.

## Lifecycle
accept validated event -> durable identity -> atomically claim -> reconcile if prior result unknown -> reserve attempt -> provider action -> verify authoritative result -> verified or bounded retry/review. No blind ambiguous writes on non-idempotent providers. Lease fencing applies only to local state; external provider must enforce its own idempotency. Incident stored transactionally with review state. Ledger retains opaque synthetic IDs; real data retention, authorization, redaction, encryption, source reconciliation and consent must be implemented for actual environment.

## Runtime and commercial boundaries
Option A client-owned official distribution subject to confirmed permitted consulting/maintenance. Option B source-built AGPL distribution, verify exact build/features and comply with source obligations. No proprietary Windmill code copied. No Windmill installation/CLI in test environment. `adapters/windmill/reference_main.py` is an offline smoke entrypoint, not deployable verified flow configuration. Use approved versioned workspace-local modules or supported package distribution; pin runtime and dependencies; preview sync scope. Do not deploy until license, runtime capability matrix, provider scopes, security and recovery checks pass.

## Production blockers
Complete Build SDK v0.7.0 source archive was supplied and consolidated separately; the shared EV snapshot matches the supplied Build baseline except for documented policy references where applicable. Actual client adoption and cross-SDK live execution remain untested. No full ASVS requirement mapping, no real provider integration, no PostgreSQL backend, no tested Windmill flows, no real notification/AI adapter, no ingestion outbox, no independent external health check, no multi-host load/soak/restore or security assessment. These are explicit implementation gaps, not optional claims of completion. See docs/PRODUCTION_GATES.md and research/REFERENCES.md. Maintain scope; add actual client modules only after discovery.


## FS-QA-001 mandatory workflow verification
Read `quality/FIKIRI_TESTING_STANDARD.md` and `AGENT_TESTING_ADDENDUM.md` for every workflow and SDK change. Preserve EV-01–EV-09 and the existing production gates. Use `quality/REQUIREMENT_TEST_MATRIX.csv` and `quality/TEST_EVIDENCE_TEMPLATE.md` or equivalent. Independently verify authoritative state, denied operations, duplicate/lost-response handling, retry budgets, recovery and cleanup; test real approved connectors, real Windmill workers and production-equivalent persistence before release. Simulated providers and SQLite lab checks are not live/production evidence. Define load/concurrency and recovery budgets before testing. Required FAIL/BLOCKED/NOT TESTED prevents production release. No automatic deployment, real customer side effects or credential exposure.


## v0.2.0 hardened validation candidate
Existing library implementation preserved, FS-QA-001 integrated into agent and production gates. Expanded SQLite laboratory checks validate state and concurrent operations, not real provider/Windmill production readiness. See `release-evidence/CONSOLIDATION.md`. SEO remains separate and unapproved for integration.

## Durable interactive intake candidate
Working-tree laboratory addition; package version remains `0.2.0` until a release candidate is approved. `intake_store.py` and `intake_recovery.py` persist incomplete inquiries, request only approved missing fields, correlate replies by client and pending request identity, and continue without sending messages. Technical retries stay in `recovery.py`. The original `{record_id, category}` contract is unchanged. Research provenance: `research/INTERACTIVE_INTAKE.md`. Production PostgreSQL persistence, application auth, live Windmill deployment, and outbound delivery remain gated.
