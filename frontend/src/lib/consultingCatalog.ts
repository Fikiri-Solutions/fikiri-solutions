/**
 * Public consulting catalog for marketing surfaces.
 * Keep labels aligned with intake where an existing service id already exists.
 */

export type ConsultingService = {
  id: string
  name: string
  headline: string
  description: string
  deliverables: string
  expect: string
  cta: string
  intakeHref: string
}

export type FlagshipOffer = {
  id: string
  name: string
  pain: string
  outcome: string
  proofLabel: string
  proofHref: string
  cta: string
  intakeHref: string
}

export type IndustryUseCase = {
  id: string
  name: string
  hook: string
  work: string
  relatedHref?: string
  relatedLabel?: string
  note?: string
}

export const CONSULTING_SERVICES: readonly ConsultingService[] = [
  {
    id: 'websites',
    name: 'Websites & Ecommerce',
    headline: 'Turn your website into a useful part of your business.',
    description:
      'Build or modernize a fast, mobile-friendly online presence that helps people get information, request quotes, book appointments, and buy from you.',
    deliverables:
      'Business websites, redesigns, product catalogs, online stores, checkout and payment integrations, booking and quote forms, customer intake, hosting setup, technical SEO foundations.',
    expect:
      'A scoped build or modernization, mobile testing, handoff and support options. Third-party payment and hosting are scoped separately.',
    cta: 'Discuss a website or store',
    intakeHref: '/intake?services=website_design_development',
  },
  {
    id: 'custom-software',
    name: 'Custom Software & Business Systems',
    headline: 'Build the tools your business actually needs.',
    description:
      'Replace scattered spreadsheets and manual handoffs with systems designed around your team, customers, and operations.',
    deliverables:
      'Custom CRMs, admin dashboards, internal tools, customer and staff portals, booking and scheduling, dispatch and field service, repair workflows, inventory and SKU management, reporting, industry-specific systems.',
    expect:
      'Discovery, phased scope, working demonstrations, permission controls, validated workflows, documentation and handoff.',
    cta: 'Discuss a custom system',
    intakeHref: '/intake?services=custom_software_systems',
  },
  {
    id: 'automation',
    name: 'Business Automation & Integrations',
    headline: 'Reduce repetitive work without replacing everything you use.',
    description:
      'Connect the tools already in your business and automate the routine steps between them, with staff review and safeguards where needed.',
    deliverables:
      'Email and document intake, lead routing, follow-up sequences, forms and CRM integrations, alerts, scheduling, task coordination, data syncing, approved API integrations and migration workflows.',
    expect:
      'An agreed workflow, documented inputs, exception handling, testing, training and maintenance options. Automations run only within approved scope.',
    cta: 'Discuss a workflow',
    intakeHref: '/intake?services=ai_business_automation',
  },
  {
    id: 'ai',
    name: 'AI Solutions & Assistants',
    headline: 'Put AI to work on a real business problem.',
    description:
      'Build practical AI capabilities around a specific task, with appropriate access controls, reliable sources and human oversight where needed.',
    deliverables:
      'Knowledge assistants, support chatbots, document extraction, routing, assisted replies, reporting, AI-assisted operations, voice and scheduling feasibility, deterministic and retrieval-based systems.',
    expect:
      'Evaluate the task and data first, select an appropriate model and architecture, test failure cases, and clearly define what the system can and cannot do.',
    cta: 'Explore an AI use case',
    intakeHref: '/intake?services=ai_solutions',
  },
  {
    id: 'growth',
    name: 'Digital Growth, SEO & Advertising',
    headline: 'Help the right customers find you and take the next step.',
    description:
      'Improve local visibility and conversion paths, report on search performance, and plan geofenced campaigns where they make sense.',
    deliverables:
      'Technical and local SEO, page and content structure, website conversion paths, lead capture and tracking, marketing integrations, analytics, local SEO reporting, radius and area geofences, Google and Meta advertising planning, approved campaign management, reporting and optimization.',
    expect:
      'Establish the baseline, define an approved budget, and measure qualified inquiries. Paid media is charged by the advertising provider. No guaranteed ranking, leads, savings or results.',
    cta: 'Discuss digital growth',
    intakeHref: '/intake?services=digital_growth',
  },
  {
    id: 'cloud',
    name: 'Cloud, Data & Security Engineering',
    headline: 'Make your systems easier to trust, maintain and recover.',
    description:
      'Improve how your business stores, integrates, migrates and protects data, with engineering suited to the size and requirements of your operation.',
    deliverables:
      'Cloud architecture and deployment planning, API integrations, secure data migrations and reconciliation, access control, security-readiness assessment, backup and recovery planning, evidence-based testing, observability and operational documentation.',
    expect:
      'Risk assessment and scoped engineering, explicit limitations and agreed validation. This is not an external audit or certification.',
    cta: 'Discuss an infrastructure or data challenge',
    intakeHref: '/intake?services=cloud_data_security',
  },
  {
    id: 'care',
    name: 'Ongoing Care & Maintenance',
    headline: 'Support after launch.',
    description:
      'Keep the systems we built or agreed to maintain running smoothly, with practical updates, troubleshooting, routine checks and small improvements.',
    deliverables:
      'Website and application care, automation and integration support, minor content and workflow updates, CRM and knowledge-base adjustments, configuration assistance, maintenance reporting.',
    expect:
      'A monthly plan with named covered systems, included time and response targets. Larger changes need separate approval and a statement of work.',
    cta: 'Discuss ongoing support',
    intakeHref: '/intake?services=ongoing_care',
  },
] as const

export const FLAGSHIP_OFFERS: readonly FlagshipOffer[] = [
  {
    id: 'customer-growth',
    name: 'Customer Growth System',
    pain: 'Inquiries come in, then stall before a quote, booking, or follow-up.',
    outcome: 'A clearer path from the first customer inquiry to a booked next step.',
    proofLabel: 'See ColorScalez on Work',
    proofHref: '/work/',
    cta: 'Discuss customer growth',
    intakeHref:
      '/intake?services=website_design_development,leads_customer_management,scheduling_operations',
  },
  {
    id: 'business-operations',
    name: 'Business Operations System',
    pain: 'The same work is split across spreadsheets, inboxes, and tools that never match.',
    outcome: 'One operating flow for records, handoffs, and the daily work behind them.',
    proofLabel: 'See Circa Educational Services on Work',
    proofHref: '/work/',
    cta: 'Discuss operations',
    intakeHref: '/intake?services=custom_software_systems,ai_business_automation',
  },
  {
    id: 'intelligent-business',
    name: 'Intelligent Business System',
    pain: 'People spend the day finding information, then repeating the same decisions.',
    outcome: 'A practical assistant or workflow that uses your sources and keeps a person in review.',
    proofLabel: 'See Symbolics Technology on Work',
    proofHref: '/work/',
    cta: 'Discuss an intelligent system',
    intakeHref: '/intake?services=ai_solutions',
  },
] as const

export const INDUSTRY_USE_CASES: readonly IndustryUseCase[] = [
  {
    id: 'automotive',
    name: 'Automotive & repair',
    hook: 'Is customer information scattered between estimates, parts and the shop floor?',
    work: 'Quote intake, repair tracking, approvals, customer updates, data validation and product workflows.',
    relatedHref: '/work/',
    relatedLabel: 'See public partnerships',
  },
  {
    id: 'home-services',
    name: 'Home services & contractors',
    hook: 'Does work get finished before the office has what it needs to invoice?',
    work: 'Service requests, scheduling, dispatch, estimates, work orders, customer follow-up and field systems.',
    relatedHref: '/industries/landscaping',
    relatedLabel: 'Landscaping workflow notes',
  },
  {
    id: 'healthcare',
    name: 'Healthcare & wellness',
    hook: 'How much front-desk time goes into repeating the same appointment information?',
    work: 'Scheduling and approved integrations, controlled AI-assisted reception and human escalation. This is operational support, not a compliance certification.',
    note: 'Operational support, not a compliance certification.',
    relatedHref: '/industries/medical',
    relatedLabel: 'Practice workflow notes',
  },
  {
    id: 'education',
    name: 'Education & tutoring',
    hook: 'Are families, tutors and administrators working across disconnected tools?',
    work: 'Website intake, scheduling, customer records, communication, portals and staff tasks.',
    relatedHref: '/work/',
    relatedLabel: 'See public partnerships',
  },
  {
    id: 'retail',
    name: 'Retail & ecommerce',
    hook: 'Should your checkout, inventory and fulfillment be talking to each other?',
    work: 'Product catalog, inventory and SKU, cart, payment, order tracking and fulfillment integrations.',
  },
  {
    id: 'hospitality',
    name: 'Hospitality, food & wholesale',
    hook: 'Do your online orders, production queue and customer records tell the same story?',
    work: 'Retail storefronts, wholesale inquiries, orders, production and reporting.',
    relatedHref: '/industries/restaurant',
    relatedLabel: 'Hospitality workflow notes',
  },
  {
    id: 'professional',
    name: 'Professional services & finance',
    hook: 'Are your specialists spending too much time chasing documents and updating spreadsheets?',
    work: 'CRM, authorized document requests, renewal and deadline tracking, data migration and reporting. No regulated advice or approval automation.',
    note: 'No regulated advice or approval automation.',
  },
  {
    id: 'nonprofits',
    name: 'Nonprofits & community organizations',
    hook: 'Is administration taking time away from the people you serve?',
    work: 'Transportation, scheduling, volunteer coordination, giving workflows and operational reporting, with human oversight.',
  },
  {
    id: 'enterprise',
    name: 'Enterprise technology & IT',
    hook: 'What happens when AI can retrieve information but the data or integrations are unreliable?',
    work: 'Knowledge systems, cloud architecture, data processing, security-readiness and product engineering.',
    relatedHref: '/work/',
    relatedLabel: 'See public partnerships',
  },
  {
    id: 'events',
    name: 'Entertainment & events',
    hook: 'Do inquiries make it reliably from first contact to bookings?',
    work: 'Booking websites, event intake, CRM handoffs, scheduling and follow-up.',
    relatedHref: '/work/',
    relatedLabel: 'See public partnerships',
  },
] as const

export const BUSINESS_PROBLEMS = [
  {
    title: 'Leads get lost',
    body: 'Inquiries sit in an inbox, phone log, or form while nobody owns the next step.',
  },
  {
    title: 'People repeat admin',
    body: 'The same customer details get typed into more than one tool, then chased again later.',
  },
  {
    title: 'Websites stay disconnected',
    body: 'The site collects interest, but quotes, bookings, and follow-up still happen by hand.',
  },
  {
    title: 'Systems do not share data',
    body: 'Staff copy information between spreadsheets, inboxes, and software that never quite match.',
  },
] as const

export const ENGAGEMENT_STEPS = [
  {
    title: 'Consult',
    body: 'We learn how work happens and recommend a practical starting point.',
  },
  {
    title: 'Scope',
    body: 'You get a proposal and statement of work. No project begins without agreement.',
  },
  {
    title: 'Build',
    body: 'We work inside the agreed scope, using existing tools where they fit.',
  },
  {
    title: 'Validate',
    body: 'We test real workflows and share what works, plus the limits.',
  },
  {
    title: 'Launch and hand off',
    body: 'You get the agreed documentation, training, access, and ownership.',
  },
  {
    title: 'Maintain',
    body: 'Optional monthly care or separately approved improvements.',
  },
] as const
