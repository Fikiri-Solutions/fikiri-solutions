# Source review 02 — Evidence trust and supply-chain integrity
Date: 2026-12-14. Status: targeted browser source inspection; not a pinned audit. Local git ls-remote failed DNS resolution. No upstream tests executed, no SDK changes.

## Source inspection ledger
All links refer to mutable upstream master snapshots. Line numbers are the retrieved snapshot's zero-based lines; total file sizes are not reviewed-line counts.
| File | Total lines | Inspected excerpts | Observation |
|---|---:|---|---|
| [verifylib.py](https://raw.githubusercontent.com/in-toto/in-toto/master/in_toto/verifylib.py) |1508| 0–110, 1035–1165, 1323–1416, 1464–1494 | Verification pipeline; signature threshold precedes artifact consensus, then rules and inspections. Command mismatch is warning only. Key lifecycle attributes external to verification. |
| [metadata.py](https://raw.githubusercontent.com/in-toto/in-toto/master/in_toto/models/metadata.py) |412|0–85,171–218| Metadata dispatches envelope/metablock; envelope delegates cryptographic verification; payload parsing separate. |
| [layout.py](https://raw.githubusercontent.com/in-toto/in-toto/master/in_toto/models/layout.py) |669|0–91,375–404| Layout inherits Signable; includes keys, steps, inspections and expiration; validates structure. |
| [common.py](https://raw.githubusercontent.com/in-toto/in-toto/master/in_toto/models/common.py) |61|0–60| Signable inherits ValidationMixin; validation dispatches _validate_ methods; canonical serialization delegated to securesystemslib. |
| [rulelib.py](https://raw.githubusercontent.com/in-toto/in-toto/master/in_toto/rulelib.py) |326|0–99| Syntax parsing separate from enforcement; typed rule categories. |

## Failure history and proposed independent acceptance tests
| ID | Evidence / limitation | Fikiri requirement and expected result |
|---|---|---|
| EV-01 | [Intermediate verification gap](https://github.com/in-toto/specification/security/advisories/GHSA-p86f-xmg6-9q4x) | Each worker verifies authorized input provenance before processing; altered input rejected before side effects. |
| EV-02 | [Cross-language glob inconsistency, May 2026](https://github.com/advisories/GHSA-pmwq-pjrm-6p5r), Go fixed in 0.11.0 | Pin policy semantics and test identical policy corpus across supported adapters; disagreement blocks approval. |
| EV-03 | [File metadata excluded](https://github.com/in-toto/specification/security/advisories/GHSA-wqrg-wjp9-wqfq) | Verify relevant filesystem metadata separately where security depends on it; changed permissions with unchanged content must not pass that control. |
| EV-04 | verifylib.py verification docstring | Required execution method is an enforced requirement, not a warning; wrong method cannot yield a passing assessment. |
| EV-05 | verifylib.py verification docstring: key lifecycle external | Verify authorized producer and current key lifecycle policy; revoked or out-of-scope signer rejected. |
| EV-06 | verify_threshold_constraints | Count independent authorized identities, not duplicate submissions; inconsistent artifact assertions block consensus. |
| EV-07 | [Sigstore Ruby advisory](https://github.com/sigstore/sigstore-ruby/security/advisories/GHSA-mhg6-2q2v-9h2c) | Valid signature with mismatched subject must fail overall; verify error propagation through wrapper and release gate. |
| EV-08 | [Upstream issue index](https://github.com/in-toto/in-toto/issues) reports invalid threshold issue; not independently reproduced | Reject thresholds below one or above eligible producer count at policy admission. |

## Adoption decision
Use established cryptographic library/attestation format after pinned dependency audit; do not copy in-toto classes or implement custom signatures. Fikiri needs an assessment-specific envelope binding tenant, system, environment, artifact, control and policy version, run ID, producer, method and result. Separate trust root provisioning from evidence ingestion. A signed assertion still does not establish an actual assessment; bind to independently controlled execution and raw results. Relevant standards: NIST SSDF, SP 800-53A, SLSA provenance, in-toto attestation. No claim of conformance.

## Remaining review
Pin commit, inspect remaining source and transitive signing dependencies, upstream tests, release history and advisory patches; execute independent negative cases. No implementation or production approval in this pass. Findings are proposed requirements, not demonstrated SDK capabilities.
