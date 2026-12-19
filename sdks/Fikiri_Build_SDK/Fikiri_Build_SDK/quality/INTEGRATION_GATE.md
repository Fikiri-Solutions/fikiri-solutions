# External providers, events and async
- Confirm official supported APIs, plans, rate limits, webhook signatures and sandbox environments.
- Idempotency key/delivery receipt, replay policy, retry/backoff, dead letter or visible failure state, timeout.
- Provider payload contract/schema/version, ordering assumptions, per-tenant isolation; prevent sensitive logs.
- Bulk imports: deterministic source IDs, stable pagination, checksums and record counts; resumability with reconciliation.
- Test duplicate and concurrent events, provider outage, malformed payload, stale cursor, partial success, and rollback.
