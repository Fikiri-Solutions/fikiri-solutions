# Deployment, operations and client ownership
- Separate development/staging/production; CI checks, protected branches, pinned dependencies, secret scanning, environment config and rollout/rollback process.
- Domain and DNS inventory; TLS; CDN and caching; email deliverability (SPF/DKIM/DMARC when relevant); provider service ownership.
- Verify logging, alerts, uptime, error tracking, health endpoints and safe incident procedures. Document RTO/RPO targets and test restoration.
- Keep complete service inventory: provider, owner, purpose, billing owner, location of data, exit path and costs. Never request passwords in plain-text forms; use delegated access or secure credential manager.
- Payments: provider-hosted payment handling, webhook verification, reconciliation and refunds; avoid storing card data.
- Deliver: runbook, admin user guide, data export, license attribution, architecture diagrams, handover checklist, acceptance signoff and post-launch support boundaries.
- Prefer narrowly scoped Cursor changes, file listing before edits, small patches, targeted tests, summarized changes and no regressing stable demos.
