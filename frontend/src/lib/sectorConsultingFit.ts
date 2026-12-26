import { CONSULTING_SERVICES, FLAGSHIP_OFFERS } from './consultingCatalog'

export type SectorConsultingService = {
  id: string
  name: string
  href: string
}

export type SectorConsultingFit = {
  problem: string
  outcome: string
  offerName: string
  services: ReadonlyArray<SectorConsultingService>
  intakeHref: string
  platformNote: string | null
  limitNote: string | null
}

type FitSpec = {
  problem: string
  outcome: string
  offerId: (typeof FLAGSHIP_OFFERS)[number]['id']
  serviceIds: ReadonlyArray<(typeof CONSULTING_SERVICES)[number]['id']>
  intakeHref: string
  platformNote?: string
  limitNote?: string
}

const CUSTOMER_GROWTH: FitSpec = {
  problem: 'Inquiries come in, then stall before a quote, booking, or follow-up.',
  outcome: 'A clearer path from the first customer inquiry to a booked next step.',
  offerId: 'customer-growth',
  serviceIds: ['websites', 'automation'],
  intakeHref:
    '/intake?services=website_design_development,leads_customer_management,scheduling_operations',
}

const OPERATIONS: FitSpec = {
  problem: 'The same work is split across spreadsheets, inboxes, and tools that never match.',
  outcome: 'One operating flow for records, handoffs, and the daily work behind them.',
  offerId: 'business-operations',
  serviceIds: ['custom-software', 'automation'],
  intakeHref: '/intake?services=custom_software_systems,ai_business_automation',
}

const INTELLIGENT: FitSpec = {
  problem: 'People spend the day finding information, then repeating the same decisions.',
  outcome: 'A practical assistant or workflow that uses your sources and keeps a person in review.',
  offerId: 'intelligent-business',
  serviceIds: ['ai', 'automation'],
  intakeHref: '/intake?services=ai_solutions,ai_business_automation',
}

const RETAIL: FitSpec = {
  problem: 'The store, inventory, and orders do not tell the same story.',
  outcome: 'A clearer path from browsing to checkout, with the back office able to fulfill it.',
  offerId: 'customer-growth',
  serviceIds: ['websites', 'custom-software'],
  intakeHref: '/intake?services=website_design_development,custom_software_systems',
}

const MSP: FitSpec = {
  problem: 'Client systems, access, and recovery depend on knowledge that lives in too few places.',
  outcome: 'A more reliable setup for data, integrations, and the next recovery.',
  offerId: 'business-operations',
  serviceIds: ['cloud', 'automation'],
  intakeHref: '/intake?services=cloud_data_security,ai_business_automation',
  platformNote: 'The Fikiri platform can fit if you want a ready workspace for email, CRM, and follow-up.',
  limitNote: 'This is scoped engineering, not an external audit or certification.',
}

const HEALTHCARE_LIMIT = 'Operational support only. This is not a compliance certification.'
const PROFESSIONAL_LIMIT = 'No regulated advice or approval automation.'

const SECTOR_FITS: Record<string, FitSpec> = {
  'landscaping-field': CUSTOMER_GROWTH,
  'trades-home': CUSTOMER_GROWTH,
  'field-service-dispatch': CUSTOMER_GROWTH,
  'cleaning-facilities': CUSTOMER_GROWTH,
  automotive: {
    ...CUSTOMER_GROWTH,
    problem: 'Estimates, approvals, and customer updates live in too many places.',
    outcome: 'A clearer path from the first inquiry to an approved job and a finished handoff.',
  },
  'restaurant-hospitality': CUSTOMER_GROWTH,
  'fitness-wellness': CUSTOMER_GROWTH,
  'events-venues': CUSTOMER_GROWTH,
  'real-estate': CUSTOMER_GROWTH,
  'medical-clinical': { ...CUSTOMER_GROWTH, limitNote: HEALTHCARE_LIMIT },
  'senior-care': { ...CUSTOMER_GROWTH, limitNote: HEALTHCARE_LIMIT },
  retail: RETAIL,
  'food-beverage-supply': RETAIL,
  'professional-services': { ...OPERATIONS, limitNote: PROFESSIONAL_LIMIT },
  insurance: { ...OPERATIONS, limitNote: PROFESSIONAL_LIMIT },
  'b2b-business-services': OPERATIONS,
  'staffing-recruiting': OPERATIONS,
  'logistics-supply-chain': OPERATIONS,
  'manufacturing-industrial': OPERATIONS,
  agriculture: OPERATIONS,
  nonprofit: OPERATIONS,
  'education-training': OPERATIONS,
  'creative-marketing-agency': OPERATIONS,
  'creator-media': CUSTOMER_GROWTH,
  'msp-tech-services': MSP,
  'saas-tech-product': {
    ...INTELLIGENT,
    serviceIds: ['ai', 'cloud'],
    intakeHref: '/intake?services=ai_solutions,cloud_data_security',
    platformNote: 'The Fikiri platform can fit if the team wants a ready email and CRM workspace.',
  },
}

const DEFAULT_FIT: FitSpec = {
  problem: 'The next step after an inquiry, handoff, or internal request is still unclear.',
  outcome: 'A practical starting point: the workflow first, then the smallest useful fix.',
  offerId: 'customer-growth',
  serviceIds: ['websites', 'automation'],
  intakeHref: '/intake',
}

function offerName(offerId: FitSpec['offerId']): string {
  return FLAGSHIP_OFFERS.find((offer) => offer.id === offerId)?.name ?? 'Customer Growth System'
}

function servicesFor(ids: FitSpec['serviceIds']): SectorConsultingService[] {
  return ids.flatMap((id) => {
    const service = CONSULTING_SERVICES.find((item) => item.id === id)
    return service ? [{ id: service.id, name: service.name, href: service.intakeHref }] : []
  })
}

export function consultingFitForSector(sectorId: string | null): SectorConsultingFit {
  const spec = (sectorId && SECTOR_FITS[sectorId]) || DEFAULT_FIT
  return {
    problem: spec.problem,
    outcome: spec.outcome,
    offerName: offerName(spec.offerId),
    services: servicesFor(spec.serviceIds),
    intakeHref: spec.intakeHref,
    platformNote: spec.platformNote ?? null,
    limitNote: spec.limitNote ?? null,
  }
}

export const SECTOR_CONSULTING_FIT_IDS = Object.keys(SECTOR_FITS)
