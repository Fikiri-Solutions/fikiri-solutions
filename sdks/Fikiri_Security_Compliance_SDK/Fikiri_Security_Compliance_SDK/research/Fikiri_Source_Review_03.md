# Fikiri Security & Compliance SDK — Source Review 03
Date: 2026-12-14. Final foundational research pass under revised scope: targeted upstream source and documentation review, not full audits. Earlier reviews 01 and 02 were reopened. Their proposed mandatory upstream checkout/test gate is superseded by the user's instruction: review relevant source, architecture, failure history and licensing; independently test Fikiri implementations. No code adoption or SDK changes in this pass.

## Inspection ledger
Line coordinates below are retrieved GitHub HTML text coordinates, not physical source line numbers. Mutable branch links are research references, not approved dependency versions.

| Project and source | Inspected symbol or material | Finding / decision |
|---|---|---|
| [Gitleaks detector](https://github.com/gitleaks/gitleaks/blob/master/detect/detect.go) | Detect, DetectContext (2387–2405); AddFinding (3129–3199) | Context-aware detection; baseline filtering precedes synchronized append. Keep baseline findings distinct from new findings. Integrate CLI, not copied regex engine. |
| [Gitleaks Git entry](https://github.com/gitleaks/gitleaks/blob/master/cmd/git.go), [rules](https://github.com/gitleaks/gitleaks/blob/master/config/rule.go) | runGit excerpt; rule structure; [CLI docs](https://github.com/gitleaks/gitleaks) | Git history and staged scans have distinct coverage; redact output and govern exclusions. |
| [OpenFGA checker](https://github.com/openfga/openfga/blob/main/internal/graph/check.go) | LocalChecker.ResolveCheck (2778–2794), delegation (2764–2774), visited paths (2917–2935) | Cancellation is an error; graph traversal has cycle detection. Do not replace relationship-based checks with simplistic RBAC. |
| [OpenFGA architecture](https://github.com/openfga/openfga/blob/main/docs/architecture/architecture.md), [check design](https://github.com/openfga/openfga/blob/main/docs/check/README.md) | Store/model/data, resolver/cache architecture | External engine candidate only; caller enforcement and consistency must be verified. |
| [OPA v1 bundle plugin](https://github.com/open-policy-agent/opa/blob/main/v1/plugins/bundle/plugin.go) | NotActivated, activated (2560–2589), initDownloaders (2608–2628) | Activation status depends on successful activation and no recorded errors; downloaded does not mean trusted or active. Full activation transaction path not traced. |
| [OPA bundle documentation](https://github.com/open-policy-agent/opa/blob/main/docs/docs/management-bundles/index.md) | Manifest schema and signing configuration | External policy engine candidate. Enforce authenticated activation and rollback policy at Fikiri boundary. |
| [Trivy OS detector](https://github.com/aquasecurity/trivy/blob/main/pkg/detector/ospkg/detect.go) | Detector, driver imports (525–580), driver supplier selection (624–650) | Detection is distribution/package-aware, not merely version comparison. Integrate scanner, preserve scope and advisory metadata. |
| [Trivy vulnerability guidance](https://github.com/aquasecurity/trivy/blob/main/docs/guide/scanner/vulnerability.md) | Advisory sources and detection-priority tradeoffs | No findings cannot prove absence of vulnerabilities. |
| [Hypothesis core](https://github.com/HypothesisWorks/hypothesis/blob/master/hypothesis/src/hypothesis/core.py) | Explicit examples (3105–3135), get_random_for_wrapped_test (3345–3370), strategy validation (3425–3435); test phase excerpt | Record seed, test configuration and execution status; use library rather than copy engine. |
| [Hypothesis internals](https://github.com/HypothesisWorks/hypothesis/blob/master/guides/internals.rst) | Conjecture typed choices and shrinking design | Use generated counterexamples as fixed regressions; not formal proof. |
| [ZAP automation](https://www.zaproxy.org/docs/automate/automation-framework/), [API](https://www.zaproxy.org/docs/api/), [authentication](https://www.zaproxy.org/docs/getting-further/authentication/authentication-methods/) | Developer documentation only: scope, discovery, authentication, scan jobs | External scanner candidate. Java scanner source not inspected in this pass; defer adoption until relevant adapter review. |

## Failure history
- [OPA unsigned bundles advisory](https://github.com/open-policy-agent/opa/security/advisories/GHSA-g2pf-6v5v-qcc8): configuration must not silently disable verification.
- [OpenFGA CVE-2026-33729](https://github.com/advisories/GHSA-h6c8-cww8-35hf), [CVE-2026-48096](https://github.com/advisories/GHSA-8396-jffm-qx4w), [timeout advisory](https://github.com/openfga/openfga/security/advisories/GHSA-637h-v79h-mvqf): cache isolation and cancellation are security properties. No exploit reproduction attempted.

## Standards cross-check
- [NIST SSDF v1.1 final](https://csrc.nist.gov/Pubs/sp/800/218/Final); [v1.2 draft](https://csrc.nist.gov/pubs/sp/800/218/r1/ipd): distinguish final requirements from drafts.
- [NIST SP 800-53A Rev 5, release 5.2.0](https://csrc.nist.gov/pubs/sp/800/53/a/r5/final): assessment outcomes and methods; no normative mapping completed.
- [OWASP ASVS 5.0.0](https://owasp.org/projects/ASVS): versioned application requirements; import requirement IDs rather than claim blanket conformance.
- [NIST NVD April 2026 operations update](https://www.nist.gov/news-events/news/2026/04/nist-updates-nvd-operations-address-record-cve-growth): enrichment coverage may be incomplete; missing severity is unknown, not low risk.
- [CISA vulnerability review](https://content.govdelivery.com/accounts/USDHSCISA/bulletins/426df53): prioritize exposure, exploitation and impact; federal directives do not automatically apply to private clients.

## Additional acceptance specifications (not executed)
| ID | Independent expected behavior |
|---|---|
| R3-01 | Invalid/nonfinite numbers, duplicate keys, invalid scope, and cumulative resource overruns are rejected before assessment. |
| R3-02 | Policy download without authenticated activation cannot satisfy readiness; rollback or failed update cannot silently authorize. |
| R3-03 | Authorization cancellation, graph cycles, dependency failure and stale permissions cannot produce unauthorized access. |
| R3-04 | Distinct security contexts cannot share authoritative cached decisions; revocation meets documented consistency bound. |
| R3-05 | Existing baseline secrets remain visible as unresolved findings; exclusions and coverage are recorded; no plaintext secret in outputs. |
| R3-06 | Unsupported packages, failed downloads, stale advisory DB or partial scan produce explicit incomplete status. |
| R3-07 | Missing vulnerability enrichment cannot be treated as safe; known exploitation and exposure inform prioritization. |
| R3-08 | Scanner adapter verifies scope and authentication coverage; no active scan outside separately authorized target. |
| R3-09 | Disabled test phases or zero executed cases cannot be represented as a successful required test. |
| R3-10 | Generated counterexamples are retained; deliberate removal of a critical guard fails independent tests. |
| R3-11 | Evidence binds tool version, configuration, policy version, artifact, scope and run; mismatches cannot clear gates. |
| R3-12 | Legal applicability unknown remains unresolved; applicable obligations requiring human review cannot be cleared solely by scanner output. |

## Consolidated implementation decisions
Retain twelve modules and existing synthetic-only v0.1.0 baseline. First correct parser and resource bounds; then versioned policy registry and assessment-run identity, authenticated evidence, lifecycle and replay controls. Use existing crypto libraries after dependency selection, not custom crypto. No external source copied. Gitleaks/Trivy/ZAP are candidate tool adapters, Cedar/OpenFGA/OPA candidate decision engines, Hypothesis candidate development dependency, OSCAL/Trestle model/interoperability references, in-toto provenance reference. Exact release, license and advisory review required before dependency adoption; upstream test execution is not required. No need to deploy all engines or scanners. Regulatory profiles are versioned and independently reviewed; security claims remain scoped to evidence.

## Limitations
Selected source excerpts and documentation only, not all files or patch paths; ZAP source remains outstanding. No repository fully audited, no upstream or SDK tests run this pass, no source copied, no production approval. No new comprehensive legal or academic sweep performed; earlier research remains supplementary. Next implementation should be validated against independent negative tests and original regression suite.
