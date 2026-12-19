# v0.1.3 — general assessment foundation, offline release candidate

## Scope and release decision
95 executable regression and assurance tests passed in the recorded lab. This is a stopping point for the general assessment foundation, not certification, production approval, or completion of every security enforcement module. Existing persistence is retained. No client or live Fikiri system was accessed. All original 79 tests are unchanged. New API: `security_sdk.assurance.finalize_assured`, `read_report`, `read_event`. Legacy APIs are lab-only and retain documented defects. Do not expose any API directly to untrusted callers.

## Operator integration sequence
1. Provision the protected ledger via pilot.provision and a private event directory (0700). Protect ancestor paths, backups, host identity, clock, and SQLite sidecars. Provision distinct policy, producer, and report signing keys outside untrusted input. Never share private keys with clients or evidence producers.
2. Construct trusted Scope and Trust from approved local configuration. Sign the exact manifest_body() JSON bytes with the policy authority using MANIFEST domain. Pin the policy digest, scope, roster (including key lifecycle and tool configuration), ledger identity, report key, accountable owner and service actor. The operator must keep trust configuration current and prevent rollback. A manifest is a per-policy authorization, not a global identity service.
3. Submit signed policy and evidence as before; use finalize_assured. Complete roster is required but does not imply control completeness. Only authenticated assertions (E2) are claimed; E3/E4 not implemented. A signed report and consumed run are committed atomically. Evidence references do not retain original evidence bytes or signature bytes; preserve originals separately if required for independent re-verification.
4. Read reports using read_report and the original trusted manifest and report public key. Do not use raw SQL report contents as assurance evidence. A signed attempt event precedes assessment and a signed rejection event links to its attempt ID after authenticated manifest validation; successful finalization is evidenced by the signed stored report. Review orphan attempts manually. read_event verifies individual record signature and filename, not completeness of the event collection. No raw input is included. Actor identifies a configured service, not an independently authenticated human. Invalid manifests and event-sink failures are not durably captured here; host-level security logging is required. Event retention/rotation, centralized collection, deletion detection, and remediation workflow are deployment responsibilities. Audit writes and SQLite commit are not one transaction.
5. Never treat these outputs as production authorization, legal determinations, or proof of executed controls. Legacy reports are not migrated into authenticated reports. All use remains synthetic. Reports are bounded to 65,536 signed bytes; large rosters can exceed this bound and be rejected safely. No cross-language canonicalization or distributed ledger guarantee.

## Evidence and acceptance mapping
| Requirement | Implementation | Executable check |
|---|---|---|
| Roster and policy binding | manifest_body / _verify_manifest | test_manifest_fields, test_roster_substitution, test_bad_manifest_signature_campaign |
| Separate signing identities | manifest_body | test_report_key_substitution, test_manifest_wrong_domain |
| Report authenticity and scope | read_report | test_report_tamper, test_report_replaced_unsigned, test_signed_wrong_context |
| No unsupported approval | read_report and pilot | test_even_signed_approval_rejected, test_roundtrip_and_provenance |
| Evidence provenance | seal callback | test_roundtrip_and_provenance |
| Local access restrictions | _protected | test_permission_rejected, test_event_directory_permissions |
| Accountable redacted events | _event / read_event | test_event_rejection_and_redaction, test_event_tamper |
| Atomic run and signed report | _finalize | test_no_report_after_invalid_submission, test_concurrent |

## Coverage across twelve modules
All 18 objectives are preserved. Governance, IAM, privacy, application, infrastructure, integration, financial, AI, supply chain, incident response, recovery, and compliance/evidence are represented as assessment objectives. Actual enforcement of authentication, tenant isolation, encryption, input sanitization, scanning, transaction integrity, AI authorization, incident containment and restoration is NOT implemented in this SDK. The general assessment foundation can represent evidence for these controls but has no independent execution adapter or authoritative requirement-level legal mappings. NIST/OWASP/CIS/OSCAL references are research inputs, not claims of conformance. Enterprise questionnaires must identify verified scope and unresolved items; independent certification or legal review where required cannot be replaced by this SDK.

## Final test scope and residual risks
The original 112-scenario legacy and 12-scenario pilot campaigns were rerun, with historical findings still reproducible on those paths. The 16 new tests target the new assurance path, including 2,000 signature changes and 64 concurrent submissions. Six targeted mutations were detected; this is not exhaustive mutation coverage. The new path has not undergone live staging, external penetration tests, full load testing, or independent assessor review. Same-ledger restore, privileged storage changes, compromised root/report keys, clock manipulation and signer collusion remain trust-boundary risks. Individual report/event signatures do not detect deletion or rollback. cryptography 46.0.4 remains the installed lab dependency with known later fixes; update and verify dependency provenance before deployment. No live or regulated data.

## Handoff
Freeze this version as the general offline foundation. Further work should be driven by concrete integration requirements, not repeated generic audits. For Now Open, a separate authorized profile should model custody, wallet/key operations, payment authorization, ledger integrity, webhook replay, chain finality/reorg handling, reconciliation, fraud, applicable financial obligations, and recovery. This release does not implement or test blockchain-specific controls.
