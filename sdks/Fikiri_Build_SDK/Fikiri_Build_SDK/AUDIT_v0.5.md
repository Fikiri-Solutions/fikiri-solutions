# v0.5 vetting and approval-safe adoption
- Preserved every v0.4 file byte-for-byte, other than added files; v0.4 entries retained.
- Reviewed module router and legal module manifest: baseline/conditional modules present; legal checker is only a completeness checker, **not** compliance certification.
- Added read-only candidate scanner and explicit hard-stop approval flow; scanner never installs or modifies a repo. It looks at filename/path indicators and a short allowlist of package manifests; no analysis of private secret values or deployed behavior.
- Validated clean archive structure and test fixtures: marketing, dashboard/accounts/payments, unrelated folder, skipped secrets, symlink, and owner-approval boundary.
- Remaining limits: no real client repos mounted; no ability to rerun their regression suites; legal requirements change by jurisdiction and need client verification/counsel as appropriate; inferred signals can false-positive or false-negative.
- No automatic rollouts, code changes, policy publishing, or live deployments are authorized by these materials.
