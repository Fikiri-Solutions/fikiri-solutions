# Frontend production checklist
- Establish brand palette, typography scale, spacing tokens, radii, layout grid, iconography, states and responsive breakpoints; do not default to generic shiny gradients or bright stock UI.
- Design navigation, mobile menus, landing pages, forms, logged-in dashboards, tables, empty/loading/error states, accessibility, confirmation and failure states.
- Mobile-first; keyboard operation, focus visibility, useful labels, contrast, reduced motion; target WCAG 2.2 AA where appropriate and verify manually.
- Performance: optimized images with ownership/provenance, responsive sizes, lazy-load when safe, font strategy, Core Web Vitals checks, no heavy effects without benefit.
- Marketing: crawlable metadata, canonical URLs, structured data where applicable, sitemap/robots, SEO content review; no fabricated testimonials or metrics.
- Components: centralized brand/config/content; semantic HTML; version and licensing reviews before dependency addition.
- Test cross-browser, screen sizes, slow connections, forms and real devices; check console, broken links and missing assets.
