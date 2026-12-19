# Fikiri v0.1.2 pilot audit — 2026-12-15

Offline audit; source unmodified. 79 regression tests passed; 33 manifest entries verified. 12 additional grouped scenarios: six verified, three assurance gaps, two trusted-operator boundary exposures and one previously documented rollback gap. The tests intentionally demonstrate gaps rather than assert that unsafe behavior is desirable. 20,000 random byte inputs, 1,000 mutated signatures and 128 nesting depths are included within the grouped scenarios, not counted as distinct vulnerabilities. Cross-process campaign uses Linux fork, 16 processes. Commit failure is injected, not actual power loss. See results.json and mutations.json for observations.

## Findings and dispositions
- P1 (known): restoring an older copy of the same ledger allows an already consumed run to be accepted. Requires externally protected monotonic state or an independent authoritative replay store. Local file permissions alone are insufficient.
- P1 (newly demonstrated): direct modification of persisted report can change its displayed approval field. No authenticated report readback exists; this does not cause SDK production authorization. Protect storage and authenticate reports before any downstream consumer relies on them.
- P1 (trust boundary): signed policy pins scope, catalog and facts but does not bind the expected signer roster; an operator-provided replacement trust configuration is accepted. Bind approved roster/configuration version to policy or a separately authenticated deployment manifest. No remote untrusted caller bypass demonstrated.
- P2 (newly demonstrated): persisted report lacks evidence-level producer, timestamp and artifact references. Preserve minimal provenance and reviewable trace links without storing raw secrets.
- P2 (trust boundary): world-writable ledger is accepted; verify ownership, permissions and secure parent directory at the deployment boundary. Do not claim protection against privileged host compromise.
- P2 (newly demonstrated): rejected submissions leave no durable security event in ledger. Add bounded, redacted security event recording and alerting, without logging secret contents.
- Complete signer roster is not complete control coverage. The test confirms unresolved controls remain unresolved and release blocked. Signed assertions still do not establish independent assessment execution. Regulatory exclusions remain unverified.

## References and scope
NIST SP 800-53A assessment approach: https://csrc.nist.gov/Pubs/sp/800/53/a/r5/final ; MITRE CWE-294 replay, CWE-345 authenticity and CWE-778 logging: https://cwe.mitre.org/data/definitions/294.html ; https://cwe.mitre.org/data/definitions/345.html ; https://cwe.mitre.org/data/definitions/778.html ; SQLite atomic commit assumptions: https://www.sqlite.org/atomiccommit.html . These are informative mappings, not certification or exhaustive CWE coverage.

Run from extracted v0.1.2 repository root: `PYTHONPATH=.:tests python /path/to/sweep.py`. No network, live system, client data, dependency upgrades, full CVE scan or production authorization. Prior 112-scenario campaign not rerun here; new tests target pilot path. Mutation results concern five selected temporary source changes, not whole-code mutation coverage.
