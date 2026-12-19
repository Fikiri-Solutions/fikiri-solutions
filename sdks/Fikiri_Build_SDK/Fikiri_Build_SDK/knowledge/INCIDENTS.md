# Failure patterns and regression playbook
Status means evidence strength, not an incident ticket in a live repository. Confirm symptoms before applying fixes.

| Symptom / prior report | Likely boundary | Proven/reported corrective pattern | Regression check |
|---|---|---|---|
| RAG KB edited but old chunks appear | stale vectors linked to document | remove old parent/chunk vector IDs, re-chunk and re-ingest, update vector_id/chunk_vector_ids/count, retain tenant metadata | retrieval after edit, shrink/grow, partial failure, cross-tenant isolation |
| Duplicate webhook effects | retries/concurrent deliveries | persistent event ID dedupe and transactional effects | replay same payload, concurrency, reordered delivery |
| Gmail refresh races or excessive status writes | concurrent provider jobs | one provider refresh per integration/user, throttle progress, serial-safe fallback | failed batch, partial batch, invalid mode, original ordering |
| Admin preview works but user sees another tenant's record | route lacks resource-scoped auth | verify tenant and resource server side on every read/write and signed URL | two tenant identities, direct URL, forged ID, role escalation |
| Chat lead captured but marked qualified too early | conflated entity states | separate captured and qualified; enforce email/company/buying signal conditions | incomplete lead, no company, duplicate capture, score threshold |
| API route changed and front/legacy breaks | contract version drift | maintain canonical route, version/schema compatibility, deprecate explicitly | tests for old and new endpoints |
| AI assistant provider unavailable | fake success/unbounded retries | health check, controlled router, honest feature disabled/503, rehearsal before demo | failure mode, no phantom message, no PII logs |
| Bulk media migration loses associations | migration without provenance | source IDs, checksums, staged import, reconciliation and restore | random sample images by job/customer, duplicates, missing records |
| UI enhancement damages existing dashboard | broad rework | preserve proven baseline, small scoped adjustments and visual regression checks | existing screens, mobile, role states, drag/drop |
| Agent tool burn and low-signal edits | excessive codebase reads, broad speculative prompts | scoped file lists, minimal changes, targeted tests, concise report | files changed match approved scope; no hidden background work |

When an issue recurs: reproduce -> isolate -> find original constraint -> minimal patch -> specific regression test -> document result. Never treat a remembered fix as proof the current code has the same root cause.
