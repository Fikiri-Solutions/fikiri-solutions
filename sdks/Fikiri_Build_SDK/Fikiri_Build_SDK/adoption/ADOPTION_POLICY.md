# Fikiri SDK Adoption & Upgrade Policy

This policy governs how an agent upgrades or adopts the Fikiri Build SDK inside an existing repository.

## Core principle

**The SDK is a decision framework, not a reason to dismantle working software.**

When adopting a newer SDK into an existing repository, the agent must preserve complete, functional, production-proven behavior unless there is a confirmed defect, security risk, contractual requirement, or explicit owner instruction requiring a change.

The goal is to improve the repository's engineering standard without regressing a system that already works.

---

## Non-negotiable adoption rules

1. **Audit the repository before changing application code.**
2. **Identify the current SDK version and current repo-specific customizations.**
3. **Do not blindly overwrite the existing SDK.**
4. **Do not blindly apply every SDK module to every repository.**
5. **Use `standards/MODULE_ROUTER.md` to select only the modules relevant to the repository's actual architecture, business model, deployment, and risk profile.**
6. **Preserve working functionality even when its implementation differs from the SDK's default example or preferred pattern.**
7. **Do not replace a complete implementation merely to make it look more like the canonical SDK.**
8. **Prefer compatibility patches and targeted hardening over rewrites.**
9. **If an existing control already satisfies the intent of an SDK rule, keep it and record the evidence.**
10. **If an SDK control is not applicable, mark it N/A rather than forcing it into the repository.**
11. **If a control is already stronger than the SDK baseline, preserve the stronger control.**
12. **If a repo-specific rule is stricter than the SDK baseline, preserve the stricter rule unless explicitly overridden by the owner.**
13. **Do not remove repo-specific behavior simply because it is absent from the new SDK.**
14. **Do not change application architecture solely because the SDK has a different reference implementation.**
15. **Do not change hosting, framework, router, authentication, database, analytics, or deployment provider solely for SDK consistency.**
16. **Do not add dependencies unless the existing stack cannot satisfy the required control cleanly.**
17. **Do not refactor unrelated files during SDK adoption.**
18. **Do not combine application feature work with SDK upgrade work unless explicitly requested.**
19. **Do not commit, push, or deploy an SDK upgrade without explicit authorization.**
20. **Every change must have a clear reason tied to a real gap.**

---

# Required upgrade workflow

## Step 1 — Detect the current state

Before editing anything, report:

```text
Repository:
Current SDK location:
Current SDK version:
Target SDK version:
Application framework:
Hosting/deployment:
Relevant SDK modules:
Repo-specific SDK customizations:
Files modified from canonical SDK:
Known working production behavior:
Known open defects:
```

Do not guess. Inspect the repository.

---

## Step 2 — Classify every target SDK change

Every new or changed SDK item must be placed into one of these categories:

### A. SAFE ADD
The new SDK file or rule does not conflict with the repository.

Examples:
- a new checklist file
- a new audit template
- a new optional quality gate

Action:
- may be added directly

### B. SAFE REPLACE
The existing SDK file is unchanged from the older canonical version and the newer canonical file is backward-compatible.

Action:
- may be replaced after comparison

### C. MERGE REQUIRED
The existing SDK file contains repo-specific edits or stronger controls.

Action:
- merge carefully
- preserve local behavior
- do not overwrite custom rules
- document the merged result

### D. ADOPT INTENT, NOT IMPLEMENTATION
The repository already satisfies the SDK requirement through a different but valid mechanism.

Example:
- SDK suggests one consent component, but the repo already has a complete CMP
- SDK suggests a specific image pipeline, but the framework's native pipeline already meets the requirement

Action:
- keep the existing implementation
- document how it satisfies the control

### E. NOT APPLICABLE
The SDK module does not apply to this repository.

Examples:
- no ecommerce checkout
- no user accounts
- no marketing email
- no children's data collection

Action:
- do not add unused infrastructure
- mark N/A with rationale

### F. DEFER / OWNER DECISION
Adoption would require business, legal, contractual, compliance, or architecture judgment.

Action:
- do not implement automatically
- report the decision needed

### G. FIX REQUIRED
A real gap, regression, security issue, or launch blocker exists.

Action:
- propose the smallest safe remediation
- test afterward

---

# Functional preservation rule

If a feature is already complete and working, the default decision is:

> **KEEP IT.**

The agent must not break down or rebuild a working implementation merely because:
- the SDK uses different naming
- the SDK shows a different framework
- a newer module contains a different example
- the implementation was built before the current SDK version
- the implementation uses a different provider
- the implementation is more customized than the SDK baseline

A working implementation should only be changed when at least one of these is true:

1. it fails the intent of the current SDK control
2. it has a confirmed security/privacy/accessibility/performance defect
3. it violates a contractual or owner requirement
4. it blocks another required control
5. the owner explicitly requests replacement

---

# No-regression rule

Before changing an existing implementation, identify:

```text
Current behavior:
Why it works:
Why change is necessary:
What must not regress:
Tests proving current behavior:
Tests proving new behavior:
Rollback path:
```

If the agent cannot explain why a working feature must change, it should not change it.

---

# Module selection rule

The Fikiri SDK is modular.

The agent must **pick and choose the modules relevant to the repository**.

Do not load or implement every module merely because it exists.

Use:
- `standards/MODULE_ROUTER.md`
- `SDK_MODULE_PICKER.md`
- project architecture
- actual product features
- deployment environment
- client requirements

Examples:

### Marketing website
Likely relevant:
- frontend quality
- website readiness
- SEO
- accessibility
- forms
- privacy/trust
- release gate

Likely not relevant:
- complex auth
- billing lifecycle
- multi-tenant isolation
- background jobs

### SaaS app
Likely relevant:
- auth
- RBAC
- tenant isolation
- billing
- frontend gate
- website readiness for public surfaces
- release gate
- observability

### Static mockup
Likely relevant:
- design quality
- responsive behavior
- accessibility
- trust/claims
- placeholder discipline

Likely deferred:
- production analytics
- live 404 status
- production HTTP headers
- backend validation

---

# Existing implementation equivalence

Agents must evaluate **intent**, not exact code shape.

If an existing implementation achieves the same or stronger outcome, record:

```text
SDK control:
Existing implementation:
Evidence:
Equivalent or stronger:
Decision: PRESERVE
```

Do not replace equivalent controls.

---

# Stronger-local-rule precedence

When these conflict:

```text
repo-specific stricter rule
vs.
generic SDK baseline
```

preserve the stricter repo rule unless:
- it is obsolete
- it creates a confirmed defect
- the owner explicitly overrides it

---

# Application-code boundary

SDK adoption should normally modify:
- SDK files
- SDK routing/configuration
- audit/checklist references
- agent instructions
- version metadata

SDK adoption should **not** automatically modify:
- product features
- database schema
- auth flows
- billing flows
- client UI
- production integrations
- deployment architecture

Application changes belong in a separate approved remediation step.

---

# Required pre-change report

Before applying an SDK update, return:

| File / Module | Current State | Target Change | Classification | Preserve Local Behavior? | Risk |
|---|---|---|---|---|---|

Also list:

```text
Safe additions:
Safe replacements:
Merge-required files:
Intent-only adoptions:
N/A modules:
Deferred/owner decisions:
Application changes required:
```

If `Application changes required` is not empty, stop before changing application code unless explicitly authorized.

---

# Required post-adoption verification

After SDK adoption:

1. Verify all internal SDK references resolve.
2. Verify `VERSION` and `fikiri-sdk.json` agree.
3. Verify module routing points to the correct new controls.
4. Verify repo-specific customizations still exist.
5. Verify no application code changed unexpectedly.
6. Verify no working behavior regressed.
7. Run relevant repository checks if any SDK-adjacent file affected execution.
8. Produce a diff summary.

Return:

```text
SDK version before:
SDK version after:

Files added:
Files replaced:
Files merged:
Files intentionally preserved:
Modules marked N/A:
Owner decisions deferred:
Application code changed: YES/NO

Regression checks:
Result:
```

---

# Upgrade decision shorthand

Use this decision order:

```text
Does the repo already satisfy the intent?
    YES -> preserve it.
    NO  -> continue.

Is the SDK control applicable?
    NO  -> mark N/A.
    YES -> continue.

Can the gap be fixed without changing working architecture?
    YES -> make the smallest safe change.
    NO  -> stop and request owner approval.

Would this change remove stronger repo-specific behavior?
    YES -> preserve the stronger behavior.
```

---

# Final directive

A successful SDK upgrade does **not** mean every repository becomes identical.

A successful SDK upgrade means:

- the repository receives the relevant improvements from the new SDK
- existing functional systems remain functional
- stronger local controls are preserved
- irrelevant modules are not forced into the project
- real gaps are identified clearly
- no application behavior is changed without justification
- no regressions are introduced merely for standardization


## Mandatory testing and release evidence (FS-QA-001)
All Fikiri work, including internal products, maintenance and client buildouts, must read `quality/FIKIRI_TESTING_STANDARD.md` and `AGENT_TESTING_ADDENDUM.md` before implementation. Apply EV-01–EV-09 and `quality/VALIDATION_PROFILES.md` proportionally; include `quality/PRODUCTION_ENGINEERING_AMENDMENTS.md` and `quality/SECURITY_CONTROL_MAP.md` for applicable controls. Record requirements and independent expected outcomes before testing; run existing regression baseline and applicable real checks; retain evidence in `templates/ENGINEERING_VALIDATION_REPORT.md` (or equivalent) and requirement matrix. Never downgrade stronger existing gates, equate mocks to real checks or report missing evidence as PASS. Required FAIL/BLOCKED/NOT TESTED blocks production approval.
