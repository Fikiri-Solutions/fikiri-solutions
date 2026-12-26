import { describe, expect, it } from 'vitest'
import {
  CONSULTING_SERVICES,
  FLAGSHIP_OFFERS,
  INDUSTRY_USE_CASES,
} from '../lib/consultingCatalog'
import { isValidServiceId } from '../lib/consultationIntake'

describe('consulting catalog', () => {
  it('exposes every public service with an intake path the form accepts', () => {
    expect(CONSULTING_SERVICES).toHaveLength(7)
    for (const service of CONSULTING_SERVICES) {
      expect(service.cta.length).toBeGreaterThan(8)
      const id = new URL(service.intakeHref, 'https://fikirisolutions.com').searchParams.get(
        'services'
      )
      expect(id).toBeTruthy()
      expect(isValidServiceId(id || '')).toBe(true)
    }
    expect(INDUSTRY_USE_CASES.length).toBeGreaterThanOrEqual(10)
  })

  it('exposes three flagship offers that prefill supported intake services', () => {
    expect(FLAGSHIP_OFFERS.map((offer) => offer.name)).toEqual([
      'Customer Growth System',
      'Business Operations System',
      'Intelligent Business System',
    ])
    for (const offer of FLAGSHIP_OFFERS) {
      expect(offer.proofHref).toBe('/work/')
      const ids = new URL(offer.intakeHref, 'https://fikirisolutions.com').searchParams
        .get('services')
        ?.split(',')
      expect(ids?.length).toBeGreaterThan(0)
      for (const id of ids || []) {
        expect(isValidServiceId(id)).toBe(true)
      }
    }
  })

  it('rejects unknown intake service ids', () => {
    expect(isValidServiceId('not_a_real_service')).toBe(false)
    expect(FLAGSHIP_OFFERS.some((offer) => offer.intakeHref.includes('free_review'))).toBe(false)
  })
})
