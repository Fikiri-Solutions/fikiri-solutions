# Research evidence — 2026-12-07

Selected public source/documentation reviewed; not a full repository audit, pinned-commit review, dependency approval or production benchmark. Before adopting a dependency, record exact release/commit, license, advisories, tests and applicability.

- B01: [TanStack Query retryer](https://github.com/TanStack/query/blob/main/packages/query-core/src/retryer.ts) — Cancellation, pause and bounded retries; cache scope must be application-specific.
- B02: [Next.js self-hosting](https://nextjs.org/docs/app/guides/self-hosting) — Multi-instance cache coordination, deployment skew and reverse proxy.
- B03: [PostgreSQL locking](https://www.postgresql.org/docs/current/explicit-locking.html) — Transaction and row locks; deadlocks require transaction-level handling.
- B04: [Google SRE cascading failures](https://sre.google/sre-book/addressing-cascading-failures/) — Bound queues, shed load, limit retries and avoid overload amplification.
- A01: [Stripe Python](https://github.com/stripe/stripe-python) — Provider-specific idempotency and retries; do not infer universal provider guarantees.
- A02: [AWS idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) — Stable client request identity; reconcile ambiguity; intent mismatches matter.
- S01: [OWASP ASVS](https://github.com/OWASP/ASVS) — Select versioned requirement identifiers and verify applicable application controls.
- S03: [NIST SSDF 1.1](https://csrc.nist.gov/pubs/sp/800/218/final) — Secure development lifecycle; organization and release process, not runtime certification.
- S02: [RFC 9700](https://www.rfc-editor.org/rfc/rfc9700.html) — OAuth security best current practice; use provider-supported secure flow.
- W01: [Windmill CLI sync](https://www.windmill.dev/docs/advanced/cli/sync) — Inspect sync scope and target; do not blindly push shared workspaces.
- W02: [Windmill license](https://github.com/windmill-labs/windmill/blob/main/LICENSE) — Review source-built versus distributed binaries and commercial arrangements.
- I01: Interactive intake source review — `research/INTERACTIVE_INTAKE.md`. Rasa slot filling, Windmill suspend/resume, Temporal request correlation, LangGraph replay safety, PostgreSQL atomic writes. Patterns adapted; frameworks not installed.

Additional references to verify at adoption: [WCAG 2.2](https://www.w3.org/TR/WCAG22/), [Core Web Vitals](https://web.dev/articles/vitals), [The Tail at Scale](https://research.google/pubs/the-tail-at-scale/), [Sagas](https://doi.org/10.1145/38713.38742), [SLSA](https://slsa.dev/), [CIS Benchmarks](https://www.cisecurity.org/cis-benchmarks), [OpenTelemetry](https://github.com/open-telemetry), [k6](https://github.com/grafana/k6), [Debezium outbox](https://debezium.io/documentation/reference/stable/transformations/outbox-event-router.html), [Toxiproxy](https://github.com/Shopify/toxiproxy), [Promptfoo](https://github.com/promptfoo/promptfoo). These are candidate references, not audited dependencies.
