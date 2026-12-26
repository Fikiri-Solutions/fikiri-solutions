import { useEffect } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'

function scrollToHashOrTop(hash: string): boolean {
  if (hash) {
    const id = decodeURIComponent(hash.replace('#', ''))
    const target = id ? document.getElementById(id) : null
    if (target) {
      target.scrollIntoView()
      return true
    }
    return false
  }
  window.scrollTo(0, 0)
  return true
}

export function ScrollToTop() {
  const { pathname, hash } = useLocation()
  const navigate = useNavigate()

  useEffect(() => {
    // Industries used to live on the homepage scroll. Keep old /#industries links working.
    if (pathname === '/' && hash === '#industries') {
      navigate('/industries', { replace: true })
      return
    }
    if (scrollToHashOrTop(hash)) return
    // Lazy marketing routes may mount the target after the first paint.
    let tries = 0
    const timer = window.setInterval(() => {
      tries += 1
      if (scrollToHashOrTop(hash) || tries > 25) window.clearInterval(timer)
    }, 40)
    return () => window.clearInterval(timer)
  }, [pathname, hash, navigate])

  return null
}
