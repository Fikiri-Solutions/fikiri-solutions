# Independent module selection (v0.4)
## Legal policies only
Read `legal-compliance/START_LEGAL_ONLY.md`; select `legal-compliance/LEGAL_MODULE_MANIFEST.json`; ignore playbooks not pertinent to the project.
## All engineering standards
Read `START_HERE.md` and `standards/MODULE_ROUTER.md`, then choose only matching patterns and gates.
## Scoped client work
Run discovery and gap assessment first, use `legal-compliance/clients/CLIENT_POLICY_GAP_TRACKER.csv` as a **research queue**. Unknown does not mean missing, and project names do not prove a website is deployed.
## Non-regression rule
No changes to existing SDK rules or live client systems in this release; additive legal module only.

## Website / frontend readiness
For any public website, landing page, website mockup intended for launch, SaaS frontend, portal, or ecommerce frontend, read `quality/WEBSITE_READINESS_GATE.md` in addition to the normal engineering route. It is a mandatory release/readiness gate, not a legal certification.

## Existing repo adoption
When upgrading an existing repository, read `adoption/ADOPTION_POLICY.md`. Preserve equivalent or stronger working implementations and select only relevant modules. The SDK is not a mandate to rewrite working architecture.


## Mandatory testing and release evidence (FS-QA-001)
All Fikiri work, including internal products, maintenance and client buildouts, must read `quality/FIKIRI_TESTING_STANDARD.md` and `AGENT_TESTING_ADDENDUM.md` before implementation. Apply EV-01–EV-09 and `quality/VALIDATION_PROFILES.md` proportionally; include `quality/PRODUCTION_ENGINEERING_AMENDMENTS.md` and `quality/SECURITY_CONTROL_MAP.md` for applicable controls. Record requirements and independent expected outcomes before testing; run existing regression baseline and applicable real checks; retain evidence in `templates/ENGINEERING_VALIDATION_REPORT.md` (or equivalent) and requirement matrix. Never downgrade stronger existing gates, equate mocks to real checks or report missing evidence as PASS. Required FAIL/BLOCKED/NOT TESTED blocks production approval.
