# Project adoption — audit first, never apply by default

1. Provide agent with `adoption/AGENT_DISCOVERY_PROMPT.md` and a local **read-only** SDK reference path.
2. The agent scans the target repo, **without installs, builds, migrations, file edits, or network calls**. Scope reads to paths and filenames, package manifests, routes and configuration without secret values; record evidence with file paths.
3. Run `python tools/repo_module_audit.py /path/to/project --output /tmp/fikiri-project-audit.json` when available (stdlib only). It emits candidate modules with confidence and paths; **not** a legal compliance determination.
4. Agent inspects evidence and existing controls, classifies `present | gap | unknown | not-applicable`, records risks, and asks the owner to approve named modules and a specific edit plan.
5. **Hard stop:** no project modifications until explicit owner approval of the named changes. Approval for one change is not approval for future changes.
6. After approval, create branch or equivalent rollback point, run baseline targeted tests, change only authorized files, run targeted regression tests then broader appropriate checks, summarize proof and remaining unknowns. No automatic deployment or legal publishing.

Keep the SDK external to the repo by default; do not copy 70+ files into every project. Prefer an explicitly versioned pointer in a small `docs/fikiri-adoption.md` after approval. Do not install git hooks, agents, dependencies or CI jobs without consent.
