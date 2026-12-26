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

  it('keeps Work between Industries and About', () => {
    const labels = buildNavLinks(false, undefined).map((l) => l.label)
    expect(labels.indexOf('Services')).toBeLessThan(labels.indexOf('Industries'))
    expect(labels.indexOf('Industries')).toBeLessThan(labels.indexOf('Work'))
    expect(labels.indexOf('Work')).toBeLessThan(labels.indexOf('About'))
    expect(labels).toContain('Discuss your project')
    expect(labels).not.toContain('Sign up')
  })

  it('sends Industries to its own path', () => {
    const industries = buildNavLinks(false, undefined).find((l) => l.label === 'Industries')
    expect(industries).toEqual({ to: '/industries', label: 'Industries' })
  })
})
