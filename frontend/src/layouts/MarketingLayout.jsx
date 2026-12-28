import { Menu, X } from 'lucide-react'
import { useState } from 'react'
import { Link, Outlet } from 'react-router-dom'
import StartButton from '../components/auth/StartButton'
import Logo from '../components/common/Logo'
import { useAuth } from '../context/AuthContext'

const links = [
  ['How it works', '/#how-it-works'],
  ['Features', '/#features'],
  ['Nutrients', '/#nutrients'],
  ['FAQ', '/#faq'],
]

/** Address of the public code, set when building. */
const source = import.meta.env.VITE_SOURCE_URL

export default function MarketingLayout() {
  const [open, setOpen] = useState(false)
  const member = useAuth().status === 'member'
  const close = () => setOpen(false)
  return (
    <>
      <a href="#main" className="fixed top-3 left-3 z-50 -translate-y-24 rounded-full bg-turmeric px-5 py-3 font-semibold text-forest focus:translate-y-0">Skip to content</a>
      <header className="sticky top-3 z-40 mx-3 mt-3" onKeyDown={(e) => e.key === 'Escape' && close()}>
        <div className="mx-auto max-w-7xl rounded-[2rem] border border-cream/15 bg-forest/85 px-4 py-2 backdrop-blur-xl sm:px-6">
          <div className="flex items-center justify-between">
            <Logo />
            <nav aria-label="Main" className="hidden gap-1 md:flex">
              {links.map(([label, to]) => <Link key={to} to={to} className="flex min-h-11 items-center rounded-full px-4 text-sm font-medium hover:bg-cream/10">{label}</Link>)}
            </nav>
            <div className="hidden items-center gap-1 md:flex">
              {!member && <Link to="/login" className="flex min-h-11 items-center rounded-full px-4 text-sm font-medium hover:bg-cream/10">Log in</Link>}
              <StartButton className="min-h-11! px-5 text-sm" />
            </div>
            <button type="button" className="grid size-11 place-items-center rounded-full hover:bg-cream/10 md:hidden" aria-expanded={open} aria-controls="mobile-menu" aria-label={open ? 'Close menu' : 'Open menu'} onClick={() => setOpen(!open)}>
              {open ? <X /> : <Menu />}
            </button>
          </div>
          <nav id="mobile-menu" aria-label="Mobile" hidden={!open} className="pt-2 pb-3 md:hidden">
            {links.map(([label, to]) => <Link key={to} to={to} onClick={close} className="flex min-h-12 items-center rounded-2xl px-3 text-lg hover:bg-cream/10">{label}</Link>)}
            {!member && <Link to="/login" onClick={close} className="flex min-h-12 items-center rounded-2xl px-3 text-lg hover:bg-cream/10">Log in</Link>}
            <StartButton onClick={close} className="mt-2 w-full" />
          </nav>
        </div>
      </header>
      <main id="main"><Outlet /></main>
      <footer className="border-t border-cream/15">
        <div className="container-page grid gap-8 py-12 md:grid-cols-[1fr_auto] md:items-end">
          <div>
            <Logo />
            <p className="mt-3 max-w-xl text-sm text-cream/75">Vitamin Rush provides nutrition education. It does not diagnose conditions, prescribe treatment or replace a qualified healthcare professional.</p>
          </div>
          <nav aria-label="Footer" className="flex flex-wrap gap-x-6 text-sm">
            {[...links, ['Dashboard', '/dashboard'], ['Privacy', '/privacy']].map(([label, to]) => <Link key={to} to={to} className="flex min-h-11 items-center underline-offset-4 hover:underline">{label}</Link>)}
            {source && <a href={source} target="_blank" rel="noreferrer" className="flex min-h-11 items-center underline-offset-4 hover:underline">Source code</a>}
          </nav>
        </div>
      </footer>
    </>
  )
}
