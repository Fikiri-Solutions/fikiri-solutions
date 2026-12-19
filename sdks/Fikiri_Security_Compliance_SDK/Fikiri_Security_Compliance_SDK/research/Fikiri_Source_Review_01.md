# Fikiri Security & Compliance SDK — source review 01
Date: 2026-12-14. Scope: foundational policy, evidence, assessment and scanner trust boundaries. No SDK changes.

## Evidence and coverage
Direct Git checkout failed (DNS resolution of github.com). Web inspection is of mutable branches, not pinned commits. No upstream tests executed, no dependency/license approval, no code adoption. No repository is fully audited.

| Project | Inspected material | Coverage | Decision |
|---|---|---|---|
| Trestle | https://github.com/oscal-compass/compliance-trestle/blob/develop/trestle/core/base_model.py — OscalBaseModel(TrestleBaseModel), assignment validation, extra fields, timestamp serializer; https://github.com/oscal-compass/compliance-trestle/blob/develop/docs/contributing/website.md | selected code and docs; parent implementation not verified | model reference only |
| Cedar | https://github.com/cedar-policy/cedar/blob/main/cedar-policy-core/src/authorizer.rs — Authorizer, is_authorized, is_authorized_core, internal evaluation and error handling | selected code; evaluator and enforcement callers not fully traced | external engine candidate only |
| OSCAL | https://pages.nist.gov/OSCAL/concepts/layer/ ; https://pages.nist.gov/OSCAL/learn/concepts/layer/assessment/assessment-results/ | model documentation | map system, plan and assessment separately |
| OPA | https://github.com/open-policy-agent/opa/security/advisories/GHSA-g2pf-6v5v-qcc8 | advisory, not patch source | candidate only; signature configuration tests |
| OpenFGA | https://github.com/openfga/openfga/security/advisories/GHSA-637h-v79h-mvqf ; https://github.com/advisories/GHSA-8396-jffm-qx4w ; https://github.com/advisories/GHSA-h6c8-cww8-35hf | advisories, not patch source | candidate only; timeout and cache tests |
| in-toto | https://github.com/in-toto/specification/security/advisories/GHSA-p86f-xmg6-9q4x ; https://github.com/in-toto/in-toto/blob/develop/README.md | specification/advisory; verifylib source retrieval attempted but relevant function not located | provenance reference; isolate signing from worker |
| Trivy | https://github.com/advisories/GHSA-mcj4-mphf-j9ff ; https://github.com/aquasecurity/trivy/blob/main/docs/guide/scanner/vulnerability.md | advisory/docs; scanner source inaccessible | candidate only; isolate and validate completeness |
| Gitleaks | https://github.com/gitleaks/gitleaks/blob/master/detect/detect.go | source page retrieved; function bodies not inspected | pending |
| Hypothesis | https://github.com/HypothesisWorks/hypothesis | repository overview only | pending |
| ZAP | https://github.com/zaproxy/zaproxy/blob/main/docs/scanners.md | scanner inventory only | pending |

## Defensive acceptance specifications (not executed)
- SEC-001: missing, invalid or unauthorized policy signature cannot activate a policy. Include rollback and revoked signer cases.
- SEC-002/003: authorization results cannot cross tenant, subject, resource, action, policy version or relevant context boundaries; revocation obeys documented consistency guarantee.
- SEC-004: timeout/cancel/partial result cannot authorize protected action or populate authoritative cache.
- SEC-005/006/007: untrusted producer, wrong artifact, stale assessment, replay or worker access to signing key cannot establish trusted evidence. Signature validity alone is insufficient.
- SEC-008/009: malformed input, nonfinite numbers and unknown legal applicability cannot become trusted decisions. Validate structure and semantics separately.
- SEC-010/011/012: corrupted scanner artifact cannot escape isolated worker; reports omit secrets; skipped or failed scans cannot be reported clean.
- SEC-013/014: dependency errors and resource exhaustion remain explicit, bounded failures.
- SEC-015: deliberately removing critical authorization check must cause independent negative tests to fail.

Standards references (not completed normative mappings): https://csrc.nist.gov/Pubs/sp/800/53/a/r5/final ; https://csrc.nist.gov/glossary/term/assessment_method ; https://pages.nist.gov/OSCAL/concepts/layer/

## Local prototype observations
Read security_sdk/core.py in existing v0.1.0. Scope checks are identifier comparisons, not actual isolation. JSON parser rejects named nonfinite constants but has no finite-float hook. Evidence digest is recomputed per record; aggregate artifact bytes are bounded but repeated hashing is not. Evidence lacks producer, policy version and assessment-run identity. Production remains hard-blocked. No modifications or tests executed in this pass.

## Exit gate
Before adoption: obtain pinned checkout, inventory files and dependencies, trace entrypoints and error paths, inspect related tests and advisory patches, verify licenses, execute upstream tests and independent integration/negative tests. Keep the baseline unchanged until this evidence is available. This report is a targeted review, not a comprehensive audit.
