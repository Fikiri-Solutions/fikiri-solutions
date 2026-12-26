import { describe, expect, it } from 'vitest'
import { analyzeSectorInput, listSectorCatalog } from '../lib/aboutSectorMatch'
import { isValidServiceId } from '../lib/consultationIntake'
import {
  consultingFitForSector,
  SECTOR_CONSULTING_FIT_IDS,
} from '../lib/sectorConsultingFit'

const EXAMPLE_HINTS = [
  'Landscaping and seasonal cleanup',
  'Auto repair shop',
  'Family dental clinic',
  'Tutoring center',
  'Neighborhood bakery / café',
  'Local retail shop',
  'Event planner or venue',
  'MSP / managed IT for SMBs',
]

describe('sector consulting fit', () => {
  it('covers every matcher sector and only uses supported intake services', () => {
    const catalogIds = listSectorCatalog().map((entry) => entry.id).sort()
    expect([...SECTOR_CONSULTING_FIT_IDS].sort()).toEqual(catalogIds)

    for (const sectorId of catalogIds) {
      const fit = consultingFitForSector(sectorId)
      expect(fit.offerName.length).toBeGreaterThan(3)
      expect(fit.problem.length).toBeGreaterThan(12)
      expect(fit.outcome.length).toBeGreaterThan(12)
      expect(fit.services.length).toBeGreaterThan(0)
      const ids = new URL(fit.intakeHref, 'https://fikirisolutions.com').searchParams
        .get('services')
        ?.split(',')
      expect(ids?.length).toBeGreaterThan(0)
      for (const id of ids || []) {
        expect(isValidServiceId(id)).toBe(true)
      }
    }
  })

  it('maps representative examples to a consulting recommendation', () => {
    for (const hint of EXAMPLE_HINTS) {
      const presentation = analyzeSectorInput(hint).presentation
      expect(presentation.status, hint).toBe('matched')
      const fit = consultingFitForSector(presentation.sectorId)
      expect(fit.offerName, hint).toMatch(/system/i)
    }

    expect(consultingFitForSector('medical-clinical').limitNote).toMatch(/not a compliance certification/i)
    expect(consultingFitForSector('insurance').limitNote).toMatch(/no regulated advice/i)
    expect(consultingFitForSector('msp-tech-services').limitNote).toMatch(/not an external audit/i)
    expect(consultingFitForSector(null).intakeHref).toBe('/intake')
  })
})
