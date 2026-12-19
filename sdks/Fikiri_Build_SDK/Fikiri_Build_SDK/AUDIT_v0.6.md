# v0.6 website readiness integration

v0.6 integrates the Fikiri Website Readiness Gate into the existing SDK rather than shipping it as a detached checklist.

## Preserved
- Existing v0.5 architecture, catalogs, legal-compliance workflow, adoption controls, quality gates and audit-first behavior.
- Existing rule that templates/checkers do not certify legal compliance.
- Existing minimal-patch, evidence-first, no-fabrication and no-automatic-rollout principles.

## Added
- `quality/WEBSITE_READINESS_GATE.md` as the canonical non-negotiable website/frontend quality gate.
- Mockup, pre-production and production operating modes.
- Evidence-backed PASS/PARTIAL/FAIL/N/A/PENDING status model.
- P0/P1/P2/P3 severity model.
- Legal/privacy/trust, security, SEO, accessibility, responsive, performance, forms, abuse prevention, routing, analytics, claims, business identity, email, SDK inventory, ethical UX, asset licensing and Fikiri-specific build controls.
- Explicit launch blockers and verification requirements.

## Routed into
- `standards/CORE_RULES.md`
- `standards/MODULE_ROUTER.md`
- `quality/FRONTEND_GATE.md`
- `checklists/END_TO_END_RELEASE_GATE.md`
- `prompts/AGENT_BUILD_DIRECTIVE.md`
- `templates/AGENT_AUDIT_PROMPT.md`
- `START_HERE.md`
- `SDK_MODULE_PICKER.md`
- `fikiri-sdk.json`

## Important boundary
This gate is a quality/readiness standard. It does not itself prove legal compliance, certification, licensing rights, or deployed behavior. Those require evidence and, where appropriate, owner/legal review.
