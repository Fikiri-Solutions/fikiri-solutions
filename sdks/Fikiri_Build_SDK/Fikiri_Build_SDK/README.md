# Fikiri Build SDK v0.8.0 — consolidated engineering knowledge system

**Start with `START_HERE.md`.** This is a modular engineering knowledge and quality system, not a site generator. Original v0.1 and v0.2 materials remain available. Read only relevant modules, preserve proven code, and distinguish historical reports from independently verified tests.

# Fikiri Build SDK

Reusable agent handoff/reference pack for Cursor, Codex, Claude Code, or any coding agent used on Fikiri client builds.

## Purpose

This is not a framework that forces every project into the same stack.

It is a curated decision kit that tells an agent:
- which proven open-source tools Fikiri prefers,
- when to use them,
- what not to overbuild,
- how to keep mockups convertible into production systems,
- how to preserve brand flexibility,
- and how to avoid reinventing commerce, motion, UI, or visual-material primitives.

## Default Fikiri stack

### General mockup
- Next.js
- TypeScript
- Tailwind CSS
- shadcn/ui
- Radix Primitives
- Lucide
- Motion
- Embla Carousel

### Premium / editorial motion
- GSAP when Motion is not enough

### Urban-luxury / chrome / glass / pearl aesthetics
- Argent
- Liquid Glass
- Aura
- MetalliCSS as a lighter static option

### Ecommerce production
- Medusa first
- Saleor or Vendure when project complexity justifies it
- PostgreSQL
- Stripe for direct payments
- Shipping provider integration when required
- Marketplace APIs treated as channels, not the permanent system of record

## Core rule

Do not install every repository.

Choose the smallest set that satisfies the project.

The SDK is a reference shelf, not a dependency bundle.

## v0.2 expanded modules
Read `AUDIT_v0.2.md`, `playbooks/`, `profiles/`, `checklists/END_TO_END_RELEASE_GATE.md` and `legal-compliance/README.md`. Original v0.1 catalog and directive retained.

Legal intake checker: `python3 tools/check_intake.py path/to/client_data_inventory.json` (nonzero exit on missing fields; **not** proof of legal compliance).

Research sources are pointers and checked references, not locally scraped archives. Legal text requires client confirmation and appropriate professional review.

## v0.6 website readiness
Public/client website and frontend work now routes through `quality/WEBSITE_READINESS_GATE.md`. The gate is stage-aware (mockup, pre-production, production), evidence-based, and non-negotiable unless the project owner explicitly overrides a specific requirement. It extends the existing frontend and end-to-end gates; it does not certify legal compliance.

## v0.6.1 safe adoption
Existing repositories now route through `adoption/ADOPTION_POLICY.md` before SDK upgrades. Agents must preserve working and stronger local implementations, select only applicable modules, and avoid application rewrites solely for SDK consistency.


## v0.8.0 consolidated release candidate
Complete v0.7.0 tree plus v0.7.1 additive engineering supplements and mandatory FS-QA-001. Start at `START_HERE.md`; see `quality/FIKIRI_TESTING_STANDARD.md`, `quality/PRODUCTION_ENGINEERING_AMENDMENTS.md`, `quality/SECURITY_CONTROL_MAP.md` and `release-evidence/CONSOLIDATION.md`. Historical overlays under `history/` are evidence only, not active installation instructions. Existing client repositories have not been modified. Run `python -m unittest discover -s tests -v` for SDK utility and routing checks; this does not certify any client application.
