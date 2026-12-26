/** Canonical production origin — keep aligned with index.html / vercel redirects. */
export const SITE_ORIGIN = 'https://fikirisolutions.com'

/** 1200×630 social card — versioned filename so chat/link scrapers refresh past cached previews. */
export const DEFAULT_OG_IMAGE = `${SITE_ORIGIN}/og-image-3f.png`

export type PublicPageSeo = {
  /** Pathname beginning with `/` (use `/` for home). */
  path: string
  title: string
  description: string
  /** Include in /sitemap.xml when true (default true). */
  sitemap?: boolean
  changefreq?: 'always' | 'hourly' | 'daily' | 'weekly' | 'monthly' | 'yearly' | 'never'
  priority?: number
  /** Optional robots override (e.g. noindex for utility pages). */
  robots?: string
}

/**
 * Indexable / shareable public marketing routes.
 * Keep in sync with App.tsx public routes and public/sitemap.xml (see tests).
 */
export const PUBLIC_PAGE_SEO: readonly PublicPageSeo[] = [
  {
    path: '/',
    title: 'Fikiri Solutions | AI, Automation & Custom Software Consulting',
    description:
      'Fikiri Solutions helps businesses attract customers, connect their systems, simplify operations, and put AI to work where it makes sense.',
    changefreq: 'daily',
    priority: 1.0,
  },
  {
    path: '/work',
    title: 'Fikiri Solutions — Work',
    description:
      'Selected client sites and design previews from Fikiri Solutions — live partnerships plus sales mockups.',
    changefreq: 'monthly',
    priority: 0.7,
  },
  {
    path: '/about',
    title: 'About Fikiri Solutions | Consulting-First Workflow Systems',
    description:
      'Learn how Fikiri maps real business workflows, then builds websites, custom systems, automation, and AI around how your team already works.',
    changefreq: 'monthly',
    priority: 0.8,
  },
  {
    path: '/contact',
    title: 'Contact Fikiri Solutions',
    description:
      'Questions, feedback, or a demo? Contact Fikiri Solutions — or start a short consultation intake so we can focus on what you need.',
    changefreq: 'monthly',
    priority: 0.8,
  },
  {
    path: '/intake',
    title: 'Consultation Intake | Fikiri Solutions',
    description:
      'Tell Fikiri what you need in about a minute — websites, custom software, automation, and more — then book a consult or request a follow-up.',
    changefreq: 'monthly',
    priority: 0.9,
  },
  {
    path: '/pricing',
    title: 'Pricing | Fikiri Solutions',
    description:
      'See how Fikiri prices consulting, implementation, and optional care, then compare published platform plans, trials, and checkout.',
    changefreq: 'weekly',
    priority: 0.9,
  },
  {
    path: '/faq',
    title: 'FAQ | Fikiri Solutions',
    description:
      'Answers about Fikiri consulting, platform plans, onboarding, integrations, pricing, and support.',
    changefreq: 'monthly',
    priority: 0.7,
  },
  {
    path: '/referrals',
    title: 'Client Referrals | Fikiri Solutions',
    description:
      'Introduce a business to Fikiri. Choose an 8% cash reward or 10% maintenance savings once their initial project is paid in full.',
    changefreq: 'monthly',
    priority: 0.6,
  },
  {
    path: '/privacy',
    title: 'Privacy Policy - Fikiri Solutions',
    description:
      'Privacy Policy for Fikiri Solutions AI-powered business automation platform, including data use, cookies, and your rights.',
    changefreq: 'monthly',
    priority: 0.4,
  },
  {
    path: '/terms',
    title: 'Terms of Service - Fikiri Solutions',
    description:
      'Terms of Service for using the Fikiri Solutions AI-powered business automation platform.',
    changefreq: 'monthly',
    priority: 0.4,
  },
  {
    path: '/sms-opt-in',
    title: 'SMS Opt-In - Fikiri Solutions',
    description:
      'Consent to receive SMS text messages from Fikiri Solutions LLC. Opt-in language and proof of consent.',
    changefreq: 'yearly',
    priority: 0.3,
  },
  {
    path: '/services-landing',
    title: 'Services | Fikiri Solutions',
    description:
      'Explore Fikiri consulting services for websites, custom software, automation, AI, digital growth, cloud and data engineering, and ongoing care.',
    changefreq: 'weekly',
    priority: 0.7,
  },
  {
    path: '/ai-landing',
    title: 'AI Assistant | Fikiri Solutions',
    description:
      'See how Fikiri’s AI assistant helps teams draft replies, prioritize work, and automate routine business communication.',
    changefreq: 'weekly',
    priority: 0.7,
  },
  {
    path: '/industries',
    title: 'Industries | Fikiri Solutions',
    description:
      'See how the same workflow problems show up across automotive, home services, healthcare, education, retail, hospitality, professional services, nonprofits, enterprise IT, and events.',
    changefreq: 'monthly',
    priority: 0.8,
  },
  {
    path: '/industries/landscaping',
    title: 'Landscaping Automation | Fikiri Solutions',
    description:
      'Workflow automation for landscaping businesses — inbound requests, follow-ups, and CRM systems tailored to field service ops.',
    changefreq: 'weekly',
    priority: 0.8,
  },
  {
    path: '/industries/restaurant',
    title: 'Restaurant Automation | Fikiri Solutions',
    description:
      'Automation for restaurants and hospitality — guest inquiries, reservations follow-up, and CRM workflows that reduce inbox chaos.',
    changefreq: 'weekly',
    priority: 0.8,
  },
  {
    path: '/industries/medical',
    title: 'Medical Practice Automation | Fikiri Solutions',
    description:
      'Practical automation for medical and dental practices — patient inquiries, scheduling follow-ups, and organized CRM workflows.',
    changefreq: 'weekly',
    priority: 0.8,
  },
  {
    path: '/install',
    title: 'Install Fikiri Chat | Fikiri Solutions',
    description:
      'Install and embed the Fikiri site assistant on WordPress, Wix, Squarespace, Shopify, and custom sites.',
    changefreq: 'monthly',
    priority: 0.5,
  },
  {
    path: '/landing-classic',
    title: 'Fikiri Solutions | Classic Landing',
    description:
      'Fikiri Solutions AI-powered business automation for email, CRM, and lead management.',
    sitemap: false,
    robots: 'noindex, follow',
  },
] as const

const byPath = new Map(PUBLIC_PAGE_SEO.map((entry) => [entry.path, entry]))

export function getPublicPageSeo(path: string): PublicPageSeo | undefined {
  const normalized = path.length > 1 && path.endsWith('/') ? path.slice(0, -1) : path || '/'
  return byPath.get(normalized === '' ? '/' : normalized)
}

export function absoluteUrl(path: string): string {
  if (path === '/') return `${SITE_ORIGIN}/`
  // Lookbook is served at /work/ so relative asset URLs resolve under that folder.
  if (path === '/work' || path === '/work/') return `${SITE_ORIGIN}/work/`
  return `${SITE_ORIGIN}${path.startsWith('/') ? path : `/${path}`}`
}

/** Entries that belong in sitemap.xml */
export function getSitemapEntries(): PublicPageSeo[] {
  return PUBLIC_PAGE_SEO.filter((e) => e.sitemap !== false)
}
