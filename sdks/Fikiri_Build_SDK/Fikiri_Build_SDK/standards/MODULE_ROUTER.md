# Module routing — read only if triggered
| Signal | Read | Required considerations |
|---|---|---|
| Public marketing site, brand | playbooks/FRONTEND_DESIGN.md; catalog/ui.md; quality/FRONTEND_GATE.md; quality/WEBSITE_READINESS_GATE.md | accessibility, real claims, consent/privacy, form delivery, mobile, SEO, performance, trust, live verification |
| Login/accounts/portals | playbooks/BACKEND_ARCHITECTURE.md; quality/ACCESS_GATE.md | RBAC, tenant ownership, sessions, PII, resets |
| CRM and pipelines | knowledge/RECENT_PROJECT_LESSONS.md; quality/ACCESS_GATE.md | lead provenance, lifecycle, filtering, audited edits |
| Third-party APIs/email/webhooks | knowledge/INCIDENTS.md; quality/INTEGRATION_GATE.md | idempotency, pagination, ordering, retries, rate limits |
| Background processing, RAG | knowledge/INCIDENTS.md; quality/INTEGRATION_GATE.md | durable work, vector lifecycle, provenance, cost |
| Images/video/history | knowledge/RECENT_PROJECT_LESSONS.md; quality/MEDIA_GATE.md | originals, derivative files, access, migration checksums |
| Payments/ecommerce | catalog/commerce.md; legal-compliance/README.md | verified provider handling, webhook replay, refunds, chargebacks, taxes/terms review |
| Minors/education | quality/ACCESS_GATE.md; legal-compliance/README.md | guardian authorization, privacy screening, role access |
| AI chat/agents | knowledge/RECENT_PROJECT_LESSONS.md | deterministic first where useful, source fidelity, evals, fallback, budgets |
| Any external client launch | checklists/END_TO_END_RELEASE_GATE.md; quality/WEBSITE_READINESS_GATE.md; delivery/CLIENT_HANDOFF.md | ownership, acceptance, privacy disclosures, website readiness evidence, rollback |
| Terms/Privacy/Cookies | legal-compliance/*; legal-compliance/ADOPTION_GATE.md | exact facts and lawful basis by jurisdiction; lawyer review if warranted |

Not every module is needed for every project. State N/A explicitly for irrelevant requirements.


## Mandatory testing and release evidence (FS-QA-001)
All Fikiri work, including internal products, maintenance and client buildouts, must read `quality/FIKIRI_TESTING_STANDARD.md` and `AGENT_TESTING_ADDENDUM.md` before implementation. Apply EV-01–EV-09 and `quality/VALIDATION_PROFILES.md` proportionally; include `quality/PRODUCTION_ENGINEERING_AMENDMENTS.md` and `quality/SECURITY_CONTROL_MAP.md` for applicable controls. Record requirements and independent expected outcomes before testing; run existing regression baseline and applicable real checks; retain evidence in `templates/ENGINEERING_VALIDATION_REPORT.md` (or equivalent) and requirement matrix. Never downgrade stronger existing gates, equate mocks to real checks or report missing evidence as PASS. Required FAIL/BLOCKED/NOT TESTED blocks production approval.
