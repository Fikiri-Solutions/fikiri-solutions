import { useEffect, useRef } from 'react'
import { useLocation } from 'react-router-dom'
import { isAppUpdateReady } from '../lib/appUpdate'

/** Loads the new deploy when the visitor moves to another page, never mid-interaction. */
export function ApplyUpdateOnNavigate() {
  const { pathname } = useLocation()
  const firstPath = useRef(pathname)

  useEffect(() => {
    if (pathname === firstPath.current) return
    if (isAppUpdateReady()) window.location.reload()
  }, [pathname])

  return null
}
