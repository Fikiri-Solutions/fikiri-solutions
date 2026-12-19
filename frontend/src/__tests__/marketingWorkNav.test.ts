import { describe, expect, it } from 'vitest'
import { buildNavLinks } from '../components/radiant/Navbar'

/**
 * Regression: the /work lookbook must be discoverable from marketing nav,
 * and must use a hard href (not React Router) so the SPA does not 404 it.
 */
describe('marketing Work nav', () => {
  it('includes Work as a hard link for guests', () => {
    const links = buildNavLinks(false, undefined)
    const work = links.find((l) => l.label === 'Work')
    expect(work).toEqual({ href: '/work/', label: 'Work' })
    expect(work && 'href' in work).toBe(true)
  })

  it('includes Work as a hard link for authenticated users', () => {
    const links = buildNavLinks(true, true)
    const work = links.find((l) => l.label === 'Work')
    expect(work).toEqual({ href: '/work/', label: 'Work' })
  })

  it('keeps Work between Pricing and About', () => {
    const labels = buildNavLinks(false, undefined).map((l) => l.label)
    expect(labels.indexOf('Pricing')).toBeLessThan(labels.indexOf('Work'))
    expect(labels.indexOf('Work')).toBeLessThan(labels.indexOf('About'))
  })
})
