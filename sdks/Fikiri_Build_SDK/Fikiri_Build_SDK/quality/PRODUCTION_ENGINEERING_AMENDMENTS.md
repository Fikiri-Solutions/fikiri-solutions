# Production engineering amendments — proposed v0.7.1
Additive to EV-01 through EV-09; existing text and profile thresholds unchanged. Apply per subsystem and risk. No automatic install, deployment or application changes.

## Chronological release sequence
1. EV-01 identify actual topology, requirements, data classes, dependency permissions, baseline and workload. Identify unknowns and owners.
2. EV-02 trace browser → edge → API authorization → domain logic → transaction → outbox/remote action → response and monitoring. Establish trust boundaries, invariants, failure and latency budgets before selecting tools.
3. Resolve applicable controls, verify existing equivalents, approve scoped changes. Implement identity and data boundaries before enabling integrations; implement persistence and operation identity before retry or watchdog; instrument before load testing.
4. EV-03/04 verify correctness and concurrency in isolated environment. EV-07 test applicable security controls throughout design and implementation, not only at release.
5. EV-05 benchmark production-equivalent build and mixed foreground/background workload; EV-06 test fault handling and restoration. EV-08 apply relevant AI/algorithm tests. EV-09 release gate and owner approval; record residual risks. Recheck runtime drift after deployment. Do not use live side effects during testing.

## Gap mapping (controls augment, not replace original EV)
| ID | Existing coverage | Additive requirement | Acceptance evidence |
|---|---|---|---|
| B01 | EV-02/03/06 partial | Abort or ignore stale requests, explicit timeout, scoped cache keys and clearing on identity changes, safe mutations, offline/error states | Reverse-order responses, logout/tenant switch, network interruption, duplicate submit |
| B02 | EV-05 existing | Rendering by route, asset/bundle budget, public/private cache separation, cache invalidation and deployment skew across replicas | Production build, mobile throttled lab and field p75 separately; no cross-user cache leak |
| B03 | EV-04 already substantial | Aggregate connection budget across app/worker replicas; pool compatibility, statement timeout, migration expand/contract where rolling deploys require it | Representative query plans, peak pool wait, real overlapping transactions, upgrade/restore |
| B04 | EV-02/05/06 partial | Replica readiness vs liveness, draining, stateless/shared sessions, version compatibility, bounded queues and overload protection when applicable | Kill one replica under load, readiness removal, no duplicate scheduled work, bounded errors |
| B05 | EV-05 already substantial | Mix foreground and automation workloads; report offered vs completed business operations, queue age, saturation, test-generator limits | Baseline/peak/spike/soak and capacity curve with hardware and workload |
| B06 | EV-06 partial | Correlation IDs across browser/API/DB/automation, structured redacted telemetry; SLO and accountable incident owner | Trace slow synthetic request; verify alert grouping, routing and redaction |
| B07 | EV-03/07 partial | Applicable WCAG 2.2 AA, manual keyboard/focus/screen-reader checks beyond automated scanner | Critical journey manual and automated evidence |
| B08 | EV-06 already substantial | Restore on isolated target with writes disabled; reconcile external effects before reopening | Recorded restore and reconciliation against RPO/RTO |

## Network and scaling policy
Define end-to-end deadline and allocate per-hop budgets; cancellation propagates where possible. Retry only eligible transient operations, use jitter, respect Retry-After within deadline; no blind retry of ambiguous writes. Use native managed edge/load balancing/pooling before adding infrastructure. For sensitive pages disable shared caches unless explicitly designed and tested; never rely on client checks for authorization. Prefer bounded queues, admission control and graceful degradation over unlimited concurrency. Do not prescribe Kubernetes or multiple replicas based solely on headcount.

## Performance evidence
Core Web Vitals good targets LCP <=2.5 s, INP <=200 ms, CLS <=0.1 at field p75 by device; laboratory proxies are not field evidence. API/queue targets approved per workload, never universally imposed. Preserve EV-05 and existing URDT-only provisional targets. Record cold/warm, peak, duration, data distribution, environment, p50/p95/p99, error budget, CPU/RAM, pool wait, queue delay and cost. A 100-person company requires measured workload, not a generic certification.

## Cross-SDK boundary
Build owns UI, API, authorization, domain rules, database invariants and source outbox. Automation owns external orchestration, durable operation identity, provider contracts, retry/reconciliation and business verification. Both use shared EV security/release rules. Source write and outbox insertion share a transaction where required; receiving workflow deduplicates; never assume exactly-once external effects. Automation must use authorized APIs rather than bypass domain invariants via direct DB writes.
