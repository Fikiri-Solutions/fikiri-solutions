# Legal-only entry point — v0.4
You can select this legal module independently of all other SDK playbooks. The standard workflow is **inventory → select → verify → draft → review → publish**. Nothing here is a legal certification or replacement for counsel.

1. Read this file and `LEGAL_MODULE_MANIFEST.json`. Do not ingest the entire SDK.
2. Complete `templates/CLIENT_POLICY_INTAKE.md` and the structured `templates/client_policy_profile.example.json`, using inspection where possible and client confirmation for gaps.
3. Use `modules/BASELINE_PRIVACY.md` and `modules/BASELINE_TERMS.md` for every relevant service. Baseline is a drafting checklist, not a legally sufficient universal policy.
4. Activate conditional modules only when facts warrant it. Mark applicability unknown rather than making legal assumptions.
5. Build the evidence / clause mapping with `templates/CLAUSE_EVIDENCE_MATRIX.csv`.
6. Produce draft privacy and terms using placeholders. `tools/legal_module_check.py` checks profile completeness and selectors, **not legal adequacy**.
7. Client confirms business facts, counsel reviews enforceability and regulated obligations, implement UI/backend requirements, archive approved version.

**Always distinguish privacy notice (describes actual data practices), Terms (governs product/service relationship), and other notices or contracts (cookie consent, DPA, BAA).** Terms may not be appropriate for a purely informational site, though basic site-use terms can be optional.
