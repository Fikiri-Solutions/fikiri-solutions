# Website/App release gate
- [ ] Client scope and architecture decision documented
- [ ] UX, brand, functional states and responsive layouts signed off
- [ ] Accessibility keyboard/manual testing and appropriate WCAG tests
- [ ] API contracts, auth, roles and negative tenant isolation tests
- [ ] Schema migrations/backups/restoration verified
- [ ] Security threat model, dependency scan, secrets and permission checks
- [ ] Privacy data inventory, legal applicability screening and reviewed policies
- [ ] Consent/rights/retention mechanisms tested where applicable
- [ ] Real provider integrations and webhooks verified; no fabricated content
- [ ] SEO, performance, cross-browser and error states checked
- [ ] Deploy/revert, uptime/alerts, log redaction and incident runbook
- [ ] Client service ownership, costs, access delegation, source and signoff documented

- [ ] For any public website/frontend, `quality/WEBSITE_READINESS_GATE.md` completed with evidence
- [ ] No fake/demo/unverified testimonials, ratings, certifications, partnerships or numerical outcome claims presented as real
- [ ] Frontend secret scan, HTTPS/canonical host, metadata, sitemap/robots, 404/status, broken links and responsive checks completed where applicable
- [ ] Form consent, marketing opt-out, third-party SDK inventory, asset provenance and data-rights operations reviewed where applicable


## FS-QA-001 release gate (all projects, risk-selected)
- [ ] Read `quality/FIKIRI_TESTING_STANDARD.md` and select applicable EV controls and risk profiles.
- [ ] All critical requirements mapped to independently expected outcomes; existing tests retained; actual state/side effects checked.
- [ ] Required real integration, security, recovery, concurrency/workload and applicable mutation/property/golden checks executed; blocked/skipped results recorded.
- [ ] Existing stronger website, access, integration, legal and adoption controls retained; no required failure or missing evidence; no critical defects or observed boundary violations.
- [ ] Evidence retained in `templates/ENGINEERING_VALIDATION_REPORT.md` or equivalent and owner approval recorded. No unconditional release on incomplete evidence.
