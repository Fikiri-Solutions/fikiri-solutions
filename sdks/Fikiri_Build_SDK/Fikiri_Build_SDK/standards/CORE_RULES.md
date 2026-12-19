# Non-negotiable engineering baseline
1. Discovery before stack choice: user journey, data, integration contracts, deployment, ownership, business constraints. Do not assume Next.js, Medusa, Postgres, or an LLM merely because referenced in SDK.
2. Separate immutable existing behavior from proposed changes; identify routes, database migrations, jobs, user roles, and security boundaries before editing.
3. Implement one end-to-end vertical slice at a time. No placeholder success states, fake testimonials, invented data, or mock payments represented as real.
4. Validate input at boundaries. Authorize on server by user, role, and tenant/resource ownership; UI hiding is not authorization. Protect sensitive logs and secrets.
5. Idempotent webhook/ETL writes; stable event identifiers, replay handling, retries with backoff, error visibility; durable async jobs if work exceeds request lifecycle.
6. Migrations reversible when feasible, backup verified, preservation of historical data and foreign-key associations, documented recovery path.
7. Provider-neutral adapters when portability is an actual requirement; avoid abstraction layers without at least one concrete use.
8. Typecheck/lint/affected tests and representative integration or end-to-end test for change. Report unrelated existing failures separately.
9. Accessible and responsive interaction: keyboard focus, semantic controls, contrast, feedback states, mobile layouts; apply WCAG 2.2 review pragmatically.
10. Data inventory and jurisdiction screening before policy drafts; legal review for regulated processing or sensitive risks. Never promise legal compliance based on template.
11. Production: owned credentials, secrets out of source control, health/readiness semantics, monitoring/alerting, incident path, backup and restoration check suitable to risk.
12. Agent economy: files list before edits; narrow search; minimal patches; scoped changes; targeted tests first; stop with concise factual summary. Never silently regress.

13. Website readiness is a release gate: public/mockup web work must route through `quality/WEBSITE_READINESS_GATE.md`; no fake reviews/ratings, unsupported compliance claims, exposed frontend secrets, broken primary forms, or unverified launch-ready claims.

14. SDK adoption must preserve functional repo-specific behavior: follow `adoption/ADOPTION_POLICY.md`, adopt controls by intent, apply only relevant modules, preserve equivalent/stronger implementations, and do not rewrite working application systems merely for SDK consistency.


## Mandatory testing and release evidence (FS-QA-001)
All Fikiri work, including internal products, maintenance and client buildouts, must read `quality/FIKIRI_TESTING_STANDARD.md` and `AGENT_TESTING_ADDENDUM.md` before implementation. Apply EV-01–EV-09 and `quality/VALIDATION_PROFILES.md` proportionally; include `quality/PRODUCTION_ENGINEERING_AMENDMENTS.md` and `quality/SECURITY_CONTROL_MAP.md` for applicable controls. Record requirements and independent expected outcomes before testing; run existing regression baseline and applicable real checks; retain evidence in `templates/ENGINEERING_VALIDATION_REPORT.md` (or equivalent) and requirement matrix. Never downgrade stronger existing gates, equate mocks to real checks or report missing evidence as PASS. Required FAIL/BLOCKED/NOT TESTED blocks production approval.
