# Upstream review and adoption boundaries
Research pass: 2026-12-14. Public architecture documentation, specifications and repository material reviewed; no full pinned checkout, dependency review or license approval. No third-party source copied or runtime packages adopted.

| Source | System context | Decision | Limitation |
|---|---|---|---|
| https://pages.nist.gov/OSCAL/concepts/layer/ | Catalog/profile, implementation and assessment are separate lifecycle artifacts | Separate control, scope and evidence concepts | Internal model only; no OSCAL validation/export |
| https://oscal-compass.dev/compliance-trestle/latest/architecture/ | OSCAL document authoring, transformations, schema and reference validation | Consider an adapter instead of reproducing document tooling | No installation or compatibility test |
| https://docs.cedarpolicy.com/auth/authorization.html | Authorization evaluation with default deny, forbid precedence, diagnostic errors; enforcement remains in application | Review future authorization adapter; keep assessment gate blocked | Not an authorization engine; no claim of Cedar-equivalent semantics |
| https://github.com/cedar-policy/cedar | Rust policy language implementation, evaluator, schema and APIs | Defer code reuse pending pinned source and integration review | No full source audit |
| https://www.openpolicyagent.org/docs/management-decision-logs | Decisions and telemetry can include sensitive input; masking occurs before upload | Emit minimal assessment metadata; do not emit evidence bytes | No production logging or OPA integration |
| https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md | Statement binds predicate to subject digest; envelope and verification establish separate trust | Bind declared evidence to a build scope and check supplied artifact bytes | No signed envelope or trusted verifier; metadata can be forged |
| https://github.com/in-toto/attestation/blob/main/docs/validation.md | Verification and subject matching precede use by policy consumers | Future signed-evidence adapter must verify identity and policy | Not implemented |
| https://www.rfc-editor.org/rfc/rfc8785.html | Canonical JSON for cross-implementation cryptographic operations | Do not invent interoperable signing format; defer signing | No JCS implementation |
| https://csrc.nist.gov/glossary/term/assessment_method | Examine, interview, test | Keep assessment methods distinct and require all selected methods | Internal method assignments not a NIST control mapping |

## Selection criteria for future adoption
Inspect pinned source and system boundaries, license, advisories, transitive dependencies, execution privileges, failure modes, actual integration tests and maintenance cost. Prefer managed controls already available to client systems where suitable. Do not import a fragment that depends on unimplemented enforcement, identity, storage or key-management assumptions. Gitleaks, Trivy, ZAP, Semgrep and other earlier candidates are intentionally not installed in this foundation.
