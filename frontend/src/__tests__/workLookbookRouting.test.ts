import { describe, expect, it } from 'vitest'
import { readFileSync, existsSync } from 'node:fs'
import { resolve } from 'node:path'
import { workLookbookAction } from '../../vite-plugin-work-lookbook'

/**
 * Regression: /work must not be swallowed by the SPA 404 middleware or miss
 * directory-index rewrites. Relative lookbook assets require the trailing slash.
 */
describe('work lookbook routing', () => {
  const root = resolve(__dirname, '../..')
  const vercel = JSON.parse(readFileSync(resolve(root, 'vercel.json'), 'utf8')) as {
    redirects: Array<{ source: string; destination: string }>
    rewrites: Array<{ source: string; destination: string }>
  }
  const middleware = readFileSync(resolve(root, 'middleware.ts'), 'utf8')
  const dataJs = readFileSync(resolve(root, 'public/work/data.js'), 'utf8')

  it('maps local /work requests onto the lookbook and leaves other paths alone', () => {
    expect(workLookbookAction('/work')).toBe('redirect')
    expect(workLookbookAction('/work/')).toBe('index')
    expect(workLookbookAction('/work/?ref=nav')).toBe('index')
    expect(workLookbookAction('/')).toBeNull()
    expect(workLookbookAction('/workshop')).toBeNull()
    expect(workLookbookAction('/work/index.html')).toBeNull()
  })

  it('redirects /work → /work/ and rewrites /work/ → index.html', () => {
    expect(vercel.redirects.some((r) => r.source === '/work' && r.destination === '/work/')).toBe(
      true
    )
    expect(
      vercel.rewrites.some((r) => r.source === '/work/' && r.destination === '/work/index.html')
    ).toBe(true)
    const spa = vercel.rewrites.find((r) => r.destination === '/index.html')
    expect(spa?.source).toContain('work(?:/|$)')
  })

  it('excludes /work from the edge middleware matcher', () => {
    expect(middleware).toMatch(/work\(\?:\/\|\$\)/)
  })

  it('ships site-bar chrome for arrival orientation back to the main site', () => {
    const html = readFileSync(resolve(root, 'public/work/index.html'), 'utf8')
    expect(html).toContain('class="site-bar"')
    expect(html).toContain('class="site-bar-back" href="/"')
    expect(html).toMatch(/styles\.css\?v=\d+/)
  })

  it('ships seven mockup thumbs referenced by data.js', () => {
    const thumbs = [...dataJs.matchAll(/thumbSrc:\s*"([^"]+)"/g)].map((m) => m[1].split('?')[0])
    expect(thumbs).toHaveLength(7)
    for (const rel of thumbs) {
      expect(existsSync(resolve(root, 'public/work', rel))).toBe(true)
    }
    expect(dataJs).toContain('voluble-khapse-43b88e.netlify.app')
  })

  // static/lookbook is the dev source; production serves public/work. They are synced by hand.
  it('keeps static/lookbook identical to public/work', () => {
    for (const file of ['index.html', 'styles.css', 'work.js', 'data.js']) {
      const shipped = readFileSync(resolve(root, 'public/work', file), 'utf8')
      const source = readFileSync(resolve(root, '../static/lookbook', file), 'utf8')
      expect(source, file).toBe(shipped)
    }
  })
})
