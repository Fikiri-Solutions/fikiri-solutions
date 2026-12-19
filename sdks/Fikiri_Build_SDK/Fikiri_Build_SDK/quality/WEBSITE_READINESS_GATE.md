# Fikiri Website Readiness Gate

This is the canonical non-negotiable website quality gate for Fikiri Solutions client builds.

Apply it to public marketing sites, landing pages, mockups intended to become real sites, SaaS frontends, portals, ecommerce frontends, and production web properties.

It complements `standards/CORE_RULES.md`, `quality/FRONTEND_GATE.md`, and `checklists/END_TO_END_RELEASE_GATE.md`.

## Operating modes

Classify the project before evaluating the gate:

- `MOCKUP`: design/prototype stage. Production infrastructure may be deferred, but fabricated reviews, ratings, certifications, customer counts, partnerships, statistics, and compliance claims are prohibited.
- `PRE_PRODUCTION`: implemented but not public. Repository, build, responsive, accessibility, forms, security, SEO, performance, claims, assets, and launch readiness are checked. Live-domain items may be `PENDING_PRODUCTION_VERIFICATION`.
- `PRODUCTION`: inspect source and verify live behavior. Source-code presence is not proof of working production behavior.

Use statuses:
- `PASS`
- `PARTIAL`
- `FAIL`
- `N/A`
- `PENDING`

Use severity:
- `P0` critical security/production risk
- `P1` high-impact customer/trust/conversion/compliance/availability issue
- `P2` important quality/maintainability issue
- `P3` low-risk polish/optimization

Every PASS requires evidence. Every PARTIAL/FAIL requires evidence plus the smallest safe recommendation. N/A is valid when justified.

## Required workflow

1. Architecture reconnaissance.
2. Audit only.
3. Approved remediation.
4. Verification.
5. Launch gate.

Do not automatically move from audit to remediation without authorization.

## Phase 0 — architecture reconnaissance

Before editing, identify:

```text
Project:
Client:
Mode:
Public URL:
Framework:
Build tool:
Frontend host:
Backend:
Database:
Router:
Authentication:
Forms:
Payment provider:
Analytics:
Email provider:
SMS provider:
CMS:
SEO implementation:
Image pipeline:
Font strategy:
Third-party SDKs:
Environment variable strategy:
Security middleware/headers:
Testing framework:
Deployment pipeline:
```

Locate the files responsible for routing, layout, metadata, forms, analytics, security, API calls, assets, configuration, and deployment.

---

# A. Legal, privacy, and trust

## A1 Privacy policy
Verify public availability where applicable, correct business identity, appropriate linking, mobile readability, no placeholders, and consistency with actual data practices. Escalate legal interpretation rather than inventing terms.

## A2 Terms of service / terms and conditions
Verify public availability where applicable, correct business/entity identity, consistency with the real service model, and no copied/template placeholders.

## A3 Refund / cancellation policy
Determine applicability from actual commerce: subscriptions, deposits, project work, digital services, completed work, cancellation flows, and checkout language. Do not invent refund terms.

## A4 Cookie / tracking disclosure
Inventory cookies, localStorage, sessionStorage, analytics, pixels, embeds, and authentication storage. Determine whether existing privacy disclosures already cover the actual behavior before recommending another policy page.

## A5 Cookie consent
Where required, verify Accept/Reject/preferences actually control relevant tracking, persist correctly, and work on mobile. Do not add cosmetic consent that changes nothing.

## A6 Form consent
For every form record:
```text
Data collected:
Purpose:
Consent required:
Consent language:
Checkbox:
Pre-checked:
Privacy link:
Marketing consent:
Consent stored:
```
Keep service/contact consent separate from marketing consent. Marketing consent must not be prechecked.

## A7 Data minimization
For questionable collected fields record:
```text
Field:
Where collected:
Where stored:
Business purpose:
Required or optional:
Recommendation:
```
Do not collect data merely because it could be useful later.

## A8 Data access / correction / deletion workflow
Document how access, correction, deletion, account deletion, and marketing opt-out requests are handled across application DB, CRM, forms/leads, payments, email, SMS, chat, analytics, booking, logs, and backups. Do not promise deletion the organization cannot operationally perform.

## A9 Children's data
Determine applicability first. If the service is not directed to children and does not knowingly collect children's data, N/A is valid. Do not add arbitrary age gates.

---

# B. Security

## B1 Secrets off the frontend
Search source, config, environment handling, built JS, source maps, and CI/deployment configuration for privileged API keys, DB credentials, JWT signing secrets, OAuth client secrets, payment secret keys, AI-provider secrets, SMTP credentials, webhook secrets, cloud credentials, and admin tokens. Public identifiers are not automatically secrets.

## B2 HTTPS
Verify HTTP→HTTPS, valid certificate, no mixed content, HTTPS API requests, deliberate canonical host, www/apex behavior, and appropriate HSTS.

## B3 Security headers
Inspect CSP, HSTS, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, and frame/clickjacking protections. Do not change blindly.

## B4 CORS
Verify API origins are deliberate and not unintentionally open.

## B5 Authentication, if applicable
Review password/session/token handling, logout, reset, protected routes, authorization, rate limits, refresh behavior, and browser-storage risks.

## B6 Production hygiene
Search for localhost, 127.0.0.1, TODO/FIXME, debug output, placeholder content, sample credentials, test users, staging URLs, and abandoned demo integrations. Investigate context before classification.

---

# C. SEO and discoverability

## C1 Meta titles/descriptions
Important public routes should have unique titles, useful descriptions, correct canonicals, appropriate indexing behavior, and no development metadata.

## C2 Social preview metadata
Verify `og:title`, `og:description`, `og:image`, `og:url`, `og:type`, and `twitter:card`; confirm public image availability and correct branding.

## C3 Favicon / brand icons
Verify the real brand icon is used; no Vite/React/default framework icon. Include Apple/PWA icons where applicable.

## C4 Sitemap
Where appropriate, verify valid XML, production domain, public/indexable routes only, no admin/private or stale routes.

## C5 robots.txt
Verify production is not accidentally blocked and crawler rules are intentional.

---

# D. Accessibility

## D1 Alt text
Meaningful images need useful alt text; decorative images need appropriate empty-alt semantics. Avoid filenames and keyword stuffing.

## D2 Color contrast
Review body text, navigation, buttons, footer, muted text, image/gradient overlays, placeholders, disabled states, and focus/hover states. Apply WCAG 2.2 pragmatically.

## D3 Keyboard navigation
Verify logical focus order, visible focus, operable menus/dialogs/forms, and no keyboard traps.

## D4 Semantic accessibility
Review heading hierarchy, labels, semantic controls, landmarks, ARIA usage, form errors, descriptive links, and reduced-motion behavior where relevant.

---

# E. Responsive design

Test representative widths around 320, 360, 375, 390, 430, and 768 px.

Verify no horizontal overflow; working navigation; unclipped hero/CTA; stable text, cards, grids and dialogs; usable forms and touch targets; readable footer; safe-area behavior; landscape usability; and no desktop regression from mobile fixes.

---

# F. Performance

## F1 Images
Audit oversized assets, over-large dimensions, duplicates, modern formats, responsive sizing, lazy loading, and LCP behavior. Do not blindly lazy-load the LCP asset.

## F2 Video / motion assets
Audit hero video, autoplay media, loops, animation libraries, mobile variants, posters, and preload strategy. Avoid forcing large desktop media onto mobile when a lighter equivalent preserves the design.

## F3 Page speed
Use Lighthouse or equivalent and record conditions. Track LCP, INP, CLS, FCP, JS payload, network requests, blocking work, third-party cost, and font behavior.

Useful targets:
- LCP <= 2.5s
- INP <= 200ms
- CLS <= 0.1

---

# G. Forms and abuse prevention

## G1 Form validation
For every public form test required fields, email/phone validation where applicable, length limits, empty/malformed input, frontend and backend validation, useful errors, success state, duplicate submission, failure handling, and accessibility. Never rely solely on client-side validation.

## G2 Spam / abuse protection
Review rate limits, honeypots, CAPTCHA/Turnstile where justified, backend validation, duplicate controls, endpoint throttling, and infrastructure protection. Prefer low-friction defenses.

---

# H. Links, routing, and errors

## H1 Custom 404
Test a nonexistent route. Verify branded UX, useful navigation, no debug output, and a true HTTP 404 where infrastructure allows. A visual SPA 404 returning HTTP 200 is only partial.

## H2 Broken links
Crawl navigation, footer, buttons, CTAs, anchors, social links, downloads, external links, `mailto:`, `tel:`, and development/staging URLs.

For failures record:
```text
Source page:
Anchor text:
Destination:
Result:
Recommended fix:
```

---

# I. Analytics and conversion

## I1 Analytics
Verify correct production initialization, no duplicate loading, SPA route tracking where applicable, useful conversion events, environment isolation, no secret exposure, and appropriate consent behavior.

## I2 Primary CTA hierarchy
Identify:
```text
Primary CTA:
Secondary CTA:
Destination:
Conversion mechanism:
```
A site can have many buttons but should have a clear primary business objective. Do not change business strategy without owner approval.

---

# J. Reviews, testimonials, claims, and trust

## J1 Reviews and testimonials
Inventory testimonials, customer quotes, star ratings, avatars, case-study statements, and customer-result claims.

Classify:
- VERIFIED
- UNVERIFIED
- DEMO
- UNKNOWN

Production must not present DEMO, UNVERIFIED, or UNKNOWN social proof as real. Never fabricate replacements.

## J2 Unsupported claims
Search for claims such as best, #1, guaranteed, 100%, proven, industry-leading, compliant, certified, trusted by, save X%, increase X%, and customer counts. Also inspect badges, images, metadata, and structured data. Every material claim needs support.

## J3 Compliance claims
Do not claim SOC 2, HIPAA, GDPR, ISO, PCI, or similar compliance/certification unless supportable. Prefer precise factual capability language when formal compliance has not been established.

---

# K. Business identity

Verify consistent legal/brand name, contact email, phone, jurisdiction where appropriate, footer, privacy/terms identity, billing/invoice identity, copyright, and social links.

Do not expose a private residential address merely to satisfy a checklist.

---

# L. Email and communications

## L1 Transactional vs marketing email
Identify the category correctly.

## L2 Marketing unsubscribe
For marketing email verify a working unsubscribe path, durable suppression, no automatic re-add, and clear sender/business identity. Do not add irrelevant unsubscribe behavior to critical transactional mail.

---

# M. Third-party services

Inventory every external service/SDK:
```text
Provider:
Purpose:
Implementation location:
Data transmitted:
Client-side or server-side:
Cookies/storage:
Credentials:
Privacy impact:
Still required:
```
Examples include analytics, Stripe, Google services, OpenAI, Twilio, email, scheduling, CAPTCHA, social embeds, CDNs, fonts, and chat systems. Remove abandoned/demo dependencies when safe.

---

# N. Ethical UX and fees

## N1 Dark patterns
Review preselected paid options, prechecked marketing consent, hidden decline controls, false urgency/scarcity, confirm-shaming, cancellation friction, misleading hierarchy, and deceptive countdowns. Normal persuasive marketing is not automatically a dark pattern.

## N2 Hidden fees
Check advertised price versus checkout, mandatory add-ons, deposits, recurring billing, processing fees, taxes, and service charges. Custom quoting is not itself a hidden-fee problem.

---

# O. Asset and license compliance

Inventory fonts, photos, stock images, icons, illustrations, video/audio, client logos, AI-generated media, templates, and open-source visual libraries.

For questionable assets record:
```text
Asset:
Path:
Source:
License:
Commercial use permitted:
Attribution required:
Proof retained:
Risk:
```

Classify as client-owned, licensed, generated, open-source, stock, or unknown. Unknown assets require verification before launch.

---

# P. Fikiri-specific build rules

## P1 Never fabricate client facts
Do not invent services, prices, hours, staff, locations, service areas, history, guarantees, certifications, reviews, partnerships, policies, or claims. Unknown stays unknown or clearly marked as placeholder in mockup mode.

## P2 Built-by attribution
Where required by agreement, verify appropriate `Built by Fikiri Solutions` attribution or the project-specific equivalent.

## P3 Preserve real client assets
Do not redraw, replace, reinterpret, or mutate client logos/brand assets unless explicitly instructed.

---

# Required output

## Executive summary
```text
PASS:
PARTIAL:
FAIL:
N/A:
PENDING:

P0:
P1:
P2:
P3:
```

## Detailed table
| ID | Requirement | Status | Severity | Evidence | Issue | Recommended action |
|---|---|---|---|---|---|---|

## Proposed changes before remediation
```text
Files requiring modification:
Files requiring creation:
Files that should not be changed:
Reason:
Regression risk:
Tests required:
```

---

# Verification after approved changes

Run the checks that actually exist in the project:
- production build
- lint
- typecheck
- affected unit tests
- integration tests
- E2E tests
- responsive checks
- Lighthouse
- link crawl
- form tests

Re-test affected gate items. A code edit is not proof of a successful fix.

---

# Launch blockers

Production launch should generally stop for unresolved:
- exposed secrets
- critical security vulnerabilities
- broken primary forms
- broken checkout/payment
- broken authentication
- fake reviews/testimonials
- materially unsupported compliance/certification claims
- production indexing accidentally blocked
- unusable primary mobile experience
- major routing failures
- critical production errors

Other issues may be accepted as documented debt only with explicit owner approval.

---

# Definition of done

A website is ready only when applicable checks have been reviewed, evidence exists for PASS claims, critical/high defects are resolved or explicitly accepted, the production build succeeds, major routes/forms/mobile behavior work, public metadata is correct, no privileged secrets are exposed, social proof and claims are legitimate, analytics/conversion paths behave as intended, legal/privacy questions are surfaced for proper review, asset provenance is acceptable, and final verification is complete.

This gate is mandatory when routed by `standards/MODULE_ROUTER.md`. It does not itself certify legal compliance.
