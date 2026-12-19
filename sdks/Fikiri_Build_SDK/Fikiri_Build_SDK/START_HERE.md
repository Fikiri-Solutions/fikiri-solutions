# Fikiri Build SDK v0.8.0 — consolidated engineering knowledge system
Updated: 2026-10-29. This is **not** a website generator and does not automatically certify compliance.

## Agent reading order (token-efficient)
1. Read `START_HERE.md` and `standards/CORE_RULES.md` (mandatory).
2. Inspect actual repo, list files, identify routes/stack/tests, read its README/config; do not edit yet.
3. Read `standards/MODULE_ROUTER.md` and select only modules relevant to task. Public/client website work routes to `quality/WEBSITE_READINESS_GATE.md`. Business/ops and payments work also select profiles from `quality/VALIDATION_PROFILES.md` and use `quality/ENGINEERING_VALIDATION_STANDARD.md` + `templates/ENGINEERING_VALIDATION_REPORT.md`.
4. Read exact matching records in `knowledge/PATTERN_REGISTRY.csv` and `knowledge/INCIDENTS.md`.
5. For fresh regulations, APIs, libraries, confirm authoritative current sources; source register is not a replacement for checking current text.
6. Produce a gap table: present / missing / uncertain / not applicable; plan smallest patch; targeted tests then wider checks if warranted.
7. Output evidence: files changed, tests actually run, results, remaining risks, client approvals needed. No success claims without verification.

## Trust tiers
- VERIFIED_ARTIFACT: backed by inspected source file and/or available test output; does NOT imply current deployment verified.
- HISTORICAL_REPORTED: described as successful in past agent conversation, not inspected against current repo.
- DESIGN_ONLY: a proposal or untested plan. Never present as shipped.
- EXTERNAL_PRIMARY: current authority or official vendor documentation; cite URL and as-of date.
- EXTERNAL_COMMUNITY: GitHub/Stack Overflow/Reddit patterns; validate before adoption.

## Change protection
Keep v0.1 catalog and v0.2 modules intact. Existing architecture wins when healthy; no bulk stack replacement. Add only relevant features to project; no speculative refactoring.

If this SDK is being introduced into or upgraded inside an existing repository, read `adoption/ADOPTION_POLICY.md` before modifying SDK or application files.


## Mandatory testing and release evidence (FS-QA-001)
All Fikiri work, including internal products, maintenance and client buildouts, must read `quality/FIKIRI_TESTING_STANDARD.md` and `AGENT_TESTING_ADDENDUM.md` before implementation. Apply EV-01–EV-09 and `quality/VALIDATION_PROFILES.md` proportionally; include `quality/PRODUCTION_ENGINEERING_AMENDMENTS.md` and `quality/SECURITY_CONTROL_MAP.md` for applicable controls. Record requirements and independent expected outcomes before testing; run existing regression baseline and applicable real checks; retain evidence in `templates/ENGINEERING_VALIDATION_REPORT.md` (or equivalent) and requirement matrix. Never downgrade stronger existing gates, equate mocks to real checks or report missing evidence as PASS. Required FAIL/BLOCKED/NOT TESTED blocks production approval.
