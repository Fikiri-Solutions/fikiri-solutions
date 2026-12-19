# Fikiri Build SDK v0.7.0 — additive upgrade
This package is an extension, not a complete SDK distribution. The original v0.6.1 archive was not accessible at packaging time. No existing SDK files are replaced by this archive.

## Adoption in the canonical SDK
1. Locate the active SDK and inspect VERSION, manifest, routing, core rules, build directive, release gates, adoption policy and local customizations. Confirm the baseline; preserve working content.
2. Copy the three supplied Markdown files into the matching quality/ and templates/ locations only after checking collisions. If a file already exists, merge required; never overwrite blindly.
3. Add references to the canonical files in the existing entrypoint, router/module picker, build directive, core rules and release gate as appropriate. Do not duplicate the standard. Keep Website Readiness and Adoption Policy intact. Select profiles by subsystem and change risk, and require report evidence before readiness claims.
4. Update VERSION, existing manifest version field(s) and changelog to 0.7.0 only after successful integration; preserve schema and unrelated metadata. Do not create a second active SDK or invent manifest keys without inspecting existing conventions.
5. Verify links, manifest parsing, existing SDK checks, routing for L1/L2/L3 and overlays, and diff against baseline. Record added/changed files and any unresolved conflicts. Run relevant project regression checks if adoption changes behavior. Remove temporary upgrade copies only after verifying the active SDK.

## Cursor handoff
Use the preceding adoption steps as instructions. Classify each change under the existing Adoption Policy (SAFE ADD, SAFE REPLACE, MERGE REQUIRED, NOT APPLICABLE as applicable). Do not modify application behavior, install tools or run expensive audits as part of SDK adoption. Report actual commands and results; do not declare v0.7.0 installed until integration is verified. URDT is the first intended pilot, not a prerequisite for installing the standard.
