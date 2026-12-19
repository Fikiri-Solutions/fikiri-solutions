# Fikiri Security & Compliance SDK v0.1.3

Offline, synthetic-only assessment foundation. **Not a production security enforcement engine, compliance determination, certification, or release authorization system.** The original core remains dependency-free. The optional signed lab path uses cryptography; no network calls, real credentials, scanners or client data. Python 3.11+ syntax; tested only on the interpreter recorded in evidence/environment.txt.

## Run
From this directory:

```sh
python -m unittest discover -s tests -p test_core.py -v
# Full suite only in an isolated lab with the documented crypto dependency:
python -m unittest discover -s tests -v
python -m security_sdk.demo
```

## Architecture and execution order
1. Establish authorized scope and immutable build identity (caller-supplied in this prototype).
2. Validate declared facts and resolve internal objectives; unknown remains unknown.
3. Validate evidence metadata, scope, method, timestamp and associated bytes against SHA-256.
4. Evaluate each objective, requiring all specified methods. Historical failures override passes; there is no remediation clearance workflow yet.
5. Produce scoped synthetic results. Production gate is always blocked.

The 18 starter objectives span the previously proposed twelve modules. They are illustrative internal objectives, not complete control implementations, normative standards mappings, or authoritative legal determinations. A false fact means declared non-applicability only, not independently established exclusion. The unconditional jurisdiction review remains pending legal review. The 30-day freshness window is a prototype policy, not a statutory deadline.

## Original unsigned core trust boundaries (historical v0.1.0)
The calling process supplies all scope, facts, timestamps, evidence assertions and bytes. Hash matching checks byte equality with a claimed digest, not source authenticity or actual execution. A caller can forge a synthetic pass; no synthetic result confers production authorization. No authentication, persistence, signed attestations, secure clock, external enforcement, client data ingestion, or live integrations exist. Do not use this library as a trust boundary for hostile callers in a shared process. No OSCAL conformance or RFC 8785 implementation is claimed. Evidence bytes are not emitted in the report; identifiers must be opaque and not contain PII. Memory limits are local safeguards, not a complete service DoS defense.

## Integration policy
No changes to Build SDK, Automation SDK, Now Open or client repositories. No automatic activation of tools or workflows. Existing SDKs were not available for inspection. Future integrations require authorized scope, compatibility and regression evidence. All twelve domain modules remain planned implementation areas, not shipped protections.

## Files
- `security_sdk/core.py`: validated models, fixed starter catalog, applicability and synthetic assessment.
- `security_sdk/demo.py`: deterministic synthetic example.
- `tests/`: executable tests for the assessment logic.
- `research/UPSTREAM_REVIEW.md`: architecture references and adoption decisions.
- `quality/REQUIREMENTS.md`: requirements, test traceability and outstanding gates.
- `evidence/`: actual local run results and environment.

## v0.1.1 signed laboratory assessment
`security_sdk/trust.py` adds a separate path: trusted operator provisions exact policy SHA-256, policy public key, immutable scope and a scoped signer roster; verifies domain-separated Ed25519 policy signature and catalog digest; verifies run validity, evidence signature, method, tool/configuration, scope, artifact and signer lifecycle; executes the original assessment; atomically consumes the run in a local SQLite ledger. The original `assess` remains available and explicitly unsigned/synthetic.

This is a bounded lab, not a deployment candidate. Installed cryptography 46.0.4 is an older release with published security fixes in subsequent releases; `requirements-lab.txt` records only the tested version and is not a production dependency recommendation. No install or upgrade was attempted. The signed path accepts a trusted caller-provisioned clock, roster, policy digest and ledger path; protect these and the ledger from modification, deletion, rollback and untrusted callers. Revocation is a supplied snapshot, not a live service. Exact policy pinning prevents substitution while the pin is trustworthy; no dynamic activation or persistent policy epoch management. Run consumption is one-shot on a shared intact ledger, not distributed exactly-once execution. The signed result itself is not signed or persisted. A signed claim does not demonstrate actual execution; no trusted runner, real enforcement, independent approval quorum, or legal determination is implemented. No policy or worker private keys are included. No cross-language canonicalization or OSCAL conformance is claimed.

See `quality/V011.md` for traceability and `research/Fikiri_Source_Review_0*.md` for prior findings.

## v0.1.2 offline pilot candidate
Use `security_sdk.pilot.provision` and `security_sdk.pilot.finalize` for new offline experiments. The original `assess_signed` is legacy laboratory compatibility only and retains known weaknesses. See `quality/V012.md` and `quality/PILOT_READINESS.md` before considering deployment. No production authorization. Run `python -m unittest discover -s tests -v` and `PYTHONPATH=.:tests python audit/audit.py` (legacy comparison, not the pilot suite).

## v0.1.3 release candidate
The current recommended **offline** assurance API is `security_sdk.assurance`. See `quality/FINAL_RELEASE.md` for operator sequence, test traceability, limitations and release decision. Previous APIs and tests are retained for reproducibility, not approved deployment. Historical sections above describe prior releases.

Run `python -m unittest discover -s tests -v`, `PYTHONPATH=.:tests python audit/audit.py`, `PYTHONPATH=.:tests python audit/pilot_v012/sweep.py`, and `python audit/final_mutations.py` from the repository root. The historical audit scripts intentionally reproduce known gaps on older API paths. Do not interpret their successful execution as absence of findings.
