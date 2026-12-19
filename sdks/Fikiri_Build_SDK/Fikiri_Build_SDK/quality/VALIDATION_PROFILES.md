# Validation profiles — v0.7.0
Select per subsystem, not merely per repository. Cross-subsystem workflows inherit the higher relevant risk. Record selection and rationale in the report. Existing SDK gates remain applicable.

| Profile | Examples | Required applicable controls |
|---|---|---|
| L1 Presentation | Marketing website | EV-01/02/03/07/09; website readiness; EV-05 page performance; form integrations as applicable |
| L2 Business | CRM, portal, scheduling | L1 where relevant plus EV-04/05/06 for data, APIs, concurrency and recovery |
| L3 High risk | Giving, payments, sensitive records, transportation | L2 plus explicit invariants, genuine concurrency, fault injection, representative peak/soak, restore test, independent verification, targeted property/mutation checks and deeper security |
| AI overlay | RAG, agents, ML, automation | EV-08 AI checks plus selected base profile |
| Algorithm overlay | Matching, routing, scientific computation | EV-08 algorithm checks plus selected base profile |

## Change proportionality
| Check | Small scoped change | Significant feature | Production release |
|---|---|---|---|
| Build/lint/types and targeted regression | Required | Required | Required |
| Unit/integration/E2E | Affected paths | Critical affected journeys | All required critical journeys |
| Performance/concurrency | If affected | If workload/state affected | Applicable profile |
| Security | Affected controls | Affected controls + boundaries | Applicable profile |
| Fault/recovery/mutation | If high-risk logic affected | Risk-selected | Applicable profile |
| Architecture | Changed boundaries only | Affected subsystems | Material system boundaries |

Do not downgrade risk to avoid testing. Document N/A and deferred gates. A small change to financial authorization is high risk regardless of line count. Reuse prior evidence only when commit delta and environment prove it remains relevant.

## Planning targets
Define numeric targets before execution: latency percentile, offered/achieved throughput, acceptable errors, dataset sizes, peak/soak duration, resource budget, recovery objectives and algorithm/model quality where relevant. Record source (owner requirement, measured baseline, or provisional assumption). For URDT pilot only, provisional standard read p95 300 ms, write p95 500 ms, peak 100 active users and spike 300; validate assumptions before acceptance. Do not transfer these numbers to unrelated projects. Zero invariant violations is required in executed scenarios; finite testing cannot prove absence of all defects.


## FS-QA-001 applicability
All profiles include the shared policy. For substantial/high-risk owned code, use its provisional 90% core branch, 80% owned statement and 85% core mutation targets with scoped definitions and risk-calibrated rationale; stronger existing controls prevail. All critical requirements mapped and mandatory evidence complete. Record workload budgets before running tests; do not generalize URDT-only targets.
