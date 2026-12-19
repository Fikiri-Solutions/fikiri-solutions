# Fikiri Solutions — Engineering Testing & Production Reliability Standard
**FS-QA-001 | v1.0 | 2026-12-11 | Mandatory engineering policy**

## Scope and non-regression
Applies to all Fikiri internal products, client deliverables, Build SDK, Automation SDK, APIs, websites, AI and integrations. Use risk-proportionate validation, not identical infrastructure for every project. Preserve existing behavior, contracts and regression tests unless a deliberate, approved change supersedes them. A new test count is not evidence of quality by itself. Existing tests may be corrected only with recorded rationale and equivalent or stronger coverage; do not weaken assertions to obtain a green build.

## Test design contract
Before implementation, identify acceptance requirements, critical invariants, supported workload, data boundaries and likely failure modes. Assign requirement IDs. Each meaningful test names the requirement or risk, defines the setup and independent expected result, performs the operation and checks exact outputs, state changes, prohibited side effects and cleanup as appropriate. Use independent golden examples, standards, hand-calculated outputs or a trusted reference rather than generating expected results from the implementation under test. Cover positive, negative, boundary, malformed, duplicate, missing and contradictory inputs. Reproduce confirmed defects before fixing them and retain their regression tests. Use deterministic seeds, bounded resources and isolated temporary data. Do not use real client data or credentials in fixtures; redact logs.

## Required layers (select by risk and record applicability)
| Layer | Required evidence |
|---|---|
| Unit | Exact business rules, boundaries, invariants, negative cases and absence of false positives. |
| Contract | Pinned upstream versions; sanitized real response fixtures; malformed, incompatible and partial data; auth, pagination and rate limits. |
| Integration | Real dependencies in isolated environment; verify persistence, permissions, side effects and actual API/browser/worker behavior. Mocks are not real integration evidence. |
| End-to-end | Representative customer journeys from entry to independently verified outcome, including a negative path. Verify state and downstream effects, not merely HTTP 200 or UI existence. |
| Security | Authorization, tenant isolation, input handling, secrets, dependency risks; SSRF/redirect/DNS/egress for crawlers; attempt prohibited operations and verify denial. |
| Performance | Measure realistic data and job volume, concurrency, bursts and sustained workloads against authorized fixtures; define latency, throughput, memory, CPU, queue and error budgets first. Record environment and limits. |
| Resilience | Dependency outages, timeouts, rate limits, partial writes, duplicate events, cancellation, process/worker failure; verify bounded retries, idempotency, recovery, integrity and cleanup. |
| Business outcome | Verify intended business outcome separately from software correctness. SEO uses independent search/lead metrics and labeled defects; do not claim causal ranking gains from test results. |

## Test effectiveness
Use statement and branch coverage as gap indicators, not proof. For critical deterministic logic, run mutation testing or documented targeted fault injection; investigate surviving non-equivalent mutants. Use property-based and fuzz tests for parsers, numeric and state invariants when warranted. Use independent golden data and differential checks where possible. Review tests for assertions that would fail if the implementation were wrong. Never substitute skipped or mocked tests for mandatory real checks. No external load tests without explicit authorization; use controlled infrastructure.

## Release gates
Mandatory: all critical requirements mapped; all required tests pass; no unresolved critical defects, confirmed security boundary violations or regressions; required live integrations, recovery and workload gates pass; known critical defects have regression tests; secrets and customer data protected. Block release when mandatory evidence is missing. Other unresolved issues require documented severity, owner and approval; no exception can silently convert a failed gate to passed.

Initial targets for substantial/high-risk owned code: >=90% core decision-branch coverage, >=80% overall owned-code statement coverage, >=85% mutation score for non-equivalent mutants in core logic (report surviving, timeout and excluded mutants). These are proposed defaults, not universal guarantees; define scope and calibrate based on risk. For SEO, >=95% precision and recall on independently labeled supported defect classes, with all known critical test defects detected. State sample counts and per-class results; missing upstream observations are unknown, never healthy by default. Set workload budgets from expected customer use before testing; a synthetic in-memory benchmark is not a production capacity claim.

## Evidence and release record
Record project, version/commit/hash, test command, environment and dependencies, fixture provenance, requirement-to-test traceability, counts by type, pass/fail/skip/blocked, coverage definition, mutation results, benchmark conditions, known defects, release decision and approvals. Keep raw logs and independent expected results. Distinguish synthetic, mocked, real and production observations. Report unexecuted checks honestly. Store evidence with the versioned project and reference it in the handoff. Do not call a build production-ready solely because tests pass.

## SDK adoption
Both SDKs must reference this canonical policy from their project instructions, quality gates and release checklist. Build SDK: enforce critical user journeys, API/data/security and applicable frontend/browser validation. Automation SDK: enforce real connector and worker tests, workflow idempotency, retries, recovery, tenant isolation, limits and side effects. Reuse existing SDK harnesses; do not introduce duplicate schedulers, databases or mandatory new frameworks. Each project must carry a requirement matrix and release evidence record; use the provided templates or equivalent existing formats. Merge policy references into existing files rather than replacing them. Re-run the existing SDK suite and verify compatibility after adoption.
