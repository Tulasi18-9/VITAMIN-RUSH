import { useEffect } from 'react'
import { useLocation } from 'react-router-dom'

/** Scrolls to the section in the URL, or to the top on a new page. */
export default function ScrollManager() {
  const { pathname, hash, key } = useLocation()
  useEffect(() => {
    const target = hash && document.getElementById(hash.slice(1))
    if (target) target.scrollIntoView()
    else window.scrollTo({ top: 0, behavior: 'instant' })
    // Changing filters keeps the pathname, so it keeps the scroll position too.
  }, [pathname, hash, hash ? key : ''])
  return null
}
