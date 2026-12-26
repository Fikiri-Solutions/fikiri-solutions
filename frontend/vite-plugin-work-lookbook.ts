/**
 * Vite's SPA fallback answers /work/ with index.html, so the React 404 page
 * appears in local review. Production already rewrites /work/ to the lookbook.
 */

import type { Plugin } from 'vite'

export function workLookbookAction(url: string | undefined): 'redirect' | 'index' | null {
  if (!url) return null
  const path = url.split('?')[0]
  if (path === '/work') return 'redirect'
  if (path === '/work/') return 'index'
  return null
}

function attach(server: { middlewares: { use: (handler: typeof middleware) => void } }) {
  server.middlewares.use(middleware)
}

function middleware(
  req: { url?: string },
  res: { statusCode: number; setHeader: (name: string, value: string) => void; end: () => void },
  next: () => void
) {
  const action = workLookbookAction(req.url)
  const query = req.url && req.url.includes('?') ? req.url.slice(req.url.indexOf('?')) : ''
  if (action === 'redirect') {
    res.statusCode = 302
    res.setHeader('Location', `/work/${query}`)
    res.end()
    return
  }
  if (action === 'index') {
    req.url = `/work/index.html${query}`
  }
  next()
}

export function serveWorkLookbook(): Plugin {
  return {
    name: 'serve-work-lookbook',
    configureServer: attach,
    configurePreviewServer: attach,
  }
}
