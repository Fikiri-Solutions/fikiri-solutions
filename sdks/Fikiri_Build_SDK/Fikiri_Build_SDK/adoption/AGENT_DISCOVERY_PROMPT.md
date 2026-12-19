# Fikiri agent discovery instruction (PLAN ONLY)

You are auditing an existing client repository. **No edits, no installs, no git operations, no network, no deployment.** Use the Fikiri SDK as a reference; never treat its suggestions as proof a repository needs a feature.

1. Confirm repo root, primary app(s), frameworks, manifest and test commands. Inspect `.gitignore`/`.env.example` filenames only; do not read `.env`, private keys, credentials, customer records, uploads, DB dumps or production logs. No secret values in outputs.
2. Run the stdlib `tools/repo_module_audit.py` from the SDK (or perform equivalent manual discovery if unavailable). Paths in evidence must exist; report uncertainty. If scan is incomplete, say so.
3. Inspect only routing-relevant SDK docs. Confirm every detection with an appropriate source location and explain why it matters. Differentiate actually implemented behavior from comments, dependencies, stubs and plans.
4. Produce the proposal in `adoption/APPROVAL_TEMPLATE.md`: baseline state, candidate and not-applicable modules, exact paths to change, tests to run, rollback strategy, legal/privacy owner inputs, estimated risk and optional phased order.
5. **STOP and ask owner:** 'Approve [explicit module IDs] and [explicit scoped edits]?'. Do not modify repository until owner explicitly approves.
6. After approval: inspect git status (do not overwrite preexisting edits); use a safe branch or backup; run baseline tests before edits; make smallest patches; run focused and relevant broader regression tests; record commands, outcomes and environmental limitations. Request separate approval for schema migrations, live-data changes, new costs, credentials, policy publication, or deployment.
7. If legal modules are selected, produce drafts only with facts confirmed by the client; flag jurisdiction applicability, cookies/consent, minors, processors and retention as conditional. No auto-publish or claim of legal sufficiency.
