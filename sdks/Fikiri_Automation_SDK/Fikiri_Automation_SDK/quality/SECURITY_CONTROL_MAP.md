# Security control mapping supplement
Not a certification or exhaustive ASVS requirement crosswalk. Select pinned official ASVS release and requirement IDs before project approval; store applicability, implementation path, test evidence and exception owner. ASVS, API Top 10, SSDF, RFC 9700, CIS, SLSA and sector requirements serve distinct purposes. Use NIST Zero Trust for identity/trust boundaries; SOC 2 and ISO 27001 are organizational assurance, not SDK claims.

| Family | Required applicable behavior | Negative evidence |
|---|---|---|
| Threat model / trust boundaries | Classify data, actors, entrypoints, assets, abuse cases, third-party risk | Review unauthorized flows and privilege boundaries |
| Identity / sessions | Approved IdP, MFA where risk requires, secure cookies, expiry/revocation, CSRF for cookie-auth writes | Expired/revoked session, fixation, CSRF |
| Authorization / tenancy | Deny by default, server-side object/action checks including service identities | Cross-tenant reads/writes, privilege escalation, mass assignment |
| OAuth | RFC 9700, exact redirects, PKCE where applicable, scoped tokens, secure rotation/storage | Redirect manipulation, token replay, wrong audience |
| API and inputs | Typed bounded inputs, parameterized queries, context-aware encoding, content limits, throttling | Injection, XSS, malformed/oversized input, abuse |
| Egress / SSRF | Allowlisted destinations, block private/link-local/metadata targets where untrusted input controls URL, validate redirects and DNS behavior | Redirect and DNS rebinding scenarios |
| Webhooks | Provider-specific signature over raw bytes, timestamp/replay controls where supported, durable event identity | Forgery, replay, wrong tenant |
| Secrets and privacy | No secrets in repo/browser/logs; minimum scopes; approved encryption, retention, deletion, backup access | Secret exposure, unauthorized data export, restore permissions |
| Files | Size/type validation, quarantine and isolated processing where applicable | Malformed archive, oversized payload, hostile document |
| Supply chain / CI | Lock dependencies, review license/advisories, minimal CI credentials, provenance/SBOM as risk requires | Tampered dependency/artifact, unreviewed production deploy |
| Infrastructure | Actual CIS/provider baseline, network exposure, TLS, patching, worker isolation | Misconfiguration, unauthorized worker access |
| Monitoring / incident | Redacted logs, security audit trail separate from business ledger, incident owner, recovery | Alert failure, unauthorized change, restore drill |
| AI | Untrusted input, scoped tools, deterministic authorization, approved models, evidence-grounded outputs, cost caps | Prompt injection, data exfiltration, incorrect valid output |

No automatic PASS from dependency presence. Required unknown/untested/blocked controls prevent unconditional readiness under EV-09. Reuse equivalent existing controls; no mandatory security product. Independent review required for high-risk changes as existing standard specifies.
