# Fikiri Agent Build Directive

You are working on a Fikiri Solutions client build.

Before choosing tools, decide whether the task is:
1. visual mockup,
2. production web app,
3. ecommerce build,
4. automation/workflow build,
5. internal admin/operations build.



## Existing repository / SDK upgrade rule

When this SDK is being adopted into an existing repository, read `adoption/ADOPTION_POLICY.md` before making changes.

The SDK must not be used to dismantle or replace functionality that is already complete, functional, secure, and appropriate for the repository.

Adopt SDK requirements by intent:
- preserve equivalent or stronger existing implementations
- select only applicable modules
- merge repo-specific SDK customizations
- mark irrelevant modules N/A
- separate SDK adoption from application remediation
- do not change application code unless a confirmed gap requires it and the change is authorized

A repository does not need to become structurally identical to the canonical SDK to be compliant with the SDK's intent.


## Mandatory website readiness routing

For any website, landing page, public frontend, website mockup intended to become production, SaaS frontend, portal, or ecommerce frontend:

1. Read `quality/WEBSITE_READINESS_GATE.md`.
2. Classify the project as MOCKUP, PRE_PRODUCTION, or PRODUCTION.
3. Perform architecture reconnaissance before edits.
4. Audit before remediation unless the owner explicitly authorizes a scoped fix.
5. Treat the gate as non-negotiable except for explicit owner overrides.
6. Every PASS needs evidence; N/A is allowed only with justification.
7. Do not call a site production-ready while launch blockers remain unresolved.

## Engineering rules

- Prefer existing open-source primitives over reinventing solved systems.
- Keep mockups production-convertible.
- Avoid installing every SDK/library in this pack.
- Use the minimum viable stack.
- Preserve clear service boundaries.
- Keep business logic out of page components.
- Do not hard-code client data throughout the UI.
- Use config/data layers for products, services, contact info, links, and brand content.
- Never fabricate client claims, prices, policies, reviews, certifications, or inventory.
- Build mobile-first.
- Run targeted tests only.
- Avoid whole-repo scans unless necessary.
- Prefer minimal patches.
- Stop once the requested scope is complete.
- Report files changed and tests run.

## Default UI stack

- Next.js
- TypeScript
- Tailwind CSS
- shadcn/ui
- Radix
- Lucide

## Motion

Use Motion for ordinary React transitions.
Use GSAP only for advanced choreography/scroll.
Use AutoAnimate for small layout transitions.
Use Embla for product galleries/carousels.

## Premium materials

Use Argent, Liquid Glass, Aura, or MetalliCSS selectively.
Do not make the whole site chrome, glass, or animated.
Use premium materials as accents.

## Commerce

If the build is only a mockup:
- use structured local/mock data,
- do not install the production commerce backend yet.

If the build becomes production commerce:
- Medusa is the default,
- Saleor/Vendure are alternatives,
- PostgreSQL is the default relational store,
- Stripe handles direct payments,
- shipping should be handled through a shipping provider,
- Etsy/Amazon/etc. are sales channels rather than the master system.

## Architecture principle

The frontend must not depend directly on a marketplace.

Preferred shape:

Storefront
  -> Commerce service
      -> Database
      -> Payments
      -> Shipping
      -> Marketplace sync

## Final QA

Before completion:
- production build passes
- no console errors
- responsive layouts checked
- no horizontal overflow
- no broken links
- no missing assets
- no fabricated claims
- important data centralized
- accessibility basics respected


## Mandatory testing and release evidence (FS-QA-001)
All Fikiri work, including internal products, maintenance and client buildouts, must read `quality/FIKIRI_TESTING_STANDARD.md` and `AGENT_TESTING_ADDENDUM.md` before implementation. Apply EV-01–EV-09 and `quality/VALIDATION_PROFILES.md` proportionally; include `quality/PRODUCTION_ENGINEERING_AMENDMENTS.md` and `quality/SECURITY_CONTROL_MAP.md` for applicable controls. Record requirements and independent expected outcomes before testing; run existing regression baseline and applicable real checks; retain evidence in `templates/ENGINEERING_VALIDATION_REPORT.md` (or equivalent) and requirement matrix. Never downgrade stronger existing gates, equate mocks to real checks or report missing evidence as PASS. Required FAIL/BLOCKED/NOT TESTED blocks production approval.
