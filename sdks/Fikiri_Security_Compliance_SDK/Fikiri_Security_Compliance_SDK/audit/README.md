# v0.1.1 independent adversarial audit

Target: unmodified v0.1.1 archive; synthetic local only. No production systems or external scanning. Reproduce from extracted SDK root with `PYTHONPATH=.:tests python /path/to/audit.py`. Original fixture reused, but expected results specified separately. `results.json` is the actual run. `baseline.txt` and `checksums.txt` are original suite and manifest checks; `mutations.json` records separate temporary-copy mutation experiments. No SDK fixes applied.

112 grouped scenarios: 99 verified, 5 stricter hardening expectations unmet, 8 trust/design boundary gaps. Groups include 10,000 random parser inputs, 2,000 altered signed payloads, 48 applicability combinations and 64 concurrent replay submissions. These are not 12,000 unique vulnerability types. Random seeds fixed. No unexpected exceptions in either fuzz campaign. The random-byte oracle checks accepted input against the standard JSON parser, not independent security semantics. Signed input mutations check rejection, not all possible signatures or parser behavior.

## Findings and triage
- P1 before production: Replay ledger schema is not verified: a pre-existing table without a unique constraint accepted repeated runs. Ledger replacement/deletion also defeats replay prevention; these two require a trusted provisioning and durability boundary. Validate schema and bind ledger identity; require durable external state for rollback resistance. Do not imply SQLite is vulnerable.
- P1 design: Authorized signer can make arbitrary synthetic assertions. Signature authenticates assertion, not observed behavior. Require trusted execution and evidence review; preserve production block.
- P1 design: Authorized policy can declare isolation not applicable without independent supporting evidence; require evidence-backed applicability and review. This is not an unauthorized policy-signature bypass.
- P2: Incomplete submission consumes the run by design; this creates a denial-of-service risk if submission endpoint access is not controlled. Define finalization semantics and required completeness; preserve failed assessment records.
- P2: Timestamp extreme offsets can raise OverflowError instead of controlled rejection. No release granted.
- P2: Corrupt and locked SQLite ledgers raise DatabaseError and OperationalError; fail closed but no structured outcome; lock held ~5 seconds. Add bounded error reporting and recovery procedures, not silent retries or fallback.
- P2: Deep nesting accepted at 2,000 levels in this environment; explicit depth limits absent. No measured exhaustion in this test.
- P2: Escaped unpaired surrogate accepted in generic JSON loader; RFC 8259 permits the grammar but warns of interoperability issues. Reject non-scalar text for signed data as stricter Fikiri policy. No demonstrated signed-context bypass.
- P2 design: Trust clock rollback within validity accepted; secure time provision remains an external assumption. Specify monotonic or trusted time strategy.
- P3 design: Unreferenced artifact with invalid digest accepted; core verifies referenced artifacts only. Either reject surplus artifacts or explicitly distinguish unused inputs from verified evidence. No false verification of referenced blob demonstrated.

## Standards mapping (informative, not certification)
- CWE-20 input validation: https://cwe.mitre.org/data/definitions/20.html
- CWE-294 replay: https://cwe.mitre.org/data/definitions/294.html
- CWE-345 authenticity: https://cwe.mitre.org/data/definitions/345.html
- CWE-400 resource management: https://cwe.mitre.org/data/definitions/400.html
- RFC 8259 JSON interoperability: https://www.rfc-editor.org/info/rfc8259/
- NIST SP 800-53A Rev 5 assessment: https://csrc.nist.gov/pubs/sp/800/53/a/r5/final
- OWASP ASVS 5.0: https://owasp.org/projects/ASVS/
- SQLite atomic commit assumptions: https://www.sqlite.org/atomiccommit.html

## Coverage boundary / outstanding
Registry represents objectives, not real controls. No deployed IAM, network, web API, payment, AI, data retention/deletion, DLP, incident response, scanner integration, vendor agreement, legal determination or operational recovery subsystem exists to test. Mark not implemented/not assessed rather than passed. No full CVE/KEV ingestion or dependency vulnerability scan executed. No formal compliance certification or comprehensive CWE mapping. Existing crypto library is 46.0.4, laboratory-only. Tests do not establish cryptographic implementation correctness beyond tested behavior. No centralized incident/finding log exists in SDK; this audit externalizes findings. Production remains blocked. Prioritize P1 trust boundaries and P2 error/validation issues before expanding feature scope.
