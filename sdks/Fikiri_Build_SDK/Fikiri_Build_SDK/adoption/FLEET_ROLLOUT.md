# Fleet rollout (manual approvals per project)

- Maintain a central registry outside client repos: project name, repo location, branch/ref, scan date, SDK version, suggested modules, owner decision, verification state and next review date. Never put customer data or secrets in the registry.
- Pilot on one low-risk existing project; freeze the reporting format. Next audit high-priority apps with actual data collection; audit-only first for every repo.
- Stages per project: `unscanned -> inventoried -> proposed -> owner-approved -> patch-tested -> accepted`; use `blocked` or `deferred` separately. Discovery cannot advance state to approved.
- Legal drafts require data flow verification, client content approval and appropriate legal review. Publishing is separately approved.
- Prioritize affected user flows over cosmetic conformity. Do not impose a technology migration to 'match SDK'.
- When successful patterns or incidents are verified in an actual repo, add dated evidence to knowledge registry; label unverified recollections as historical only.
