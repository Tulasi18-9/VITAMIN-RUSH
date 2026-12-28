import { Home, LayoutDashboard, LogOut } from 'lucide-react'
import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import Logo from '../components/common/Logo'
import CompareTray from '../components/food/CompareTray'
import { useAuth } from '../context/AuthContext'
import { modules } from '../utils/modules'

const item = 'flex min-h-11 shrink-0 items-center gap-3 rounded-2xl px-4 text-sm font-medium'

/** Only finished modules are links. The rest are plain text, so nothing here is a dead button. */
export default function AppLayout() {
  const { logout } = useAuth()
  const [logoutError, setLogoutError] = useState('')
  const live = [{ id: 'overview', name: 'Overview', icon: LayoutDashboard, path: '/dashboard' }, ...modules.filter((m) => m.path)]
  const upcoming = modules.filter((m) => !m.path).sort((a, b) => a.phase - b.phase)
  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[17rem_minmax(0,1fr)]">
      <aside className="relative border-cream/15 px-4 py-4 max-lg:border-b lg:sticky lg:top-0 lg:h-dvh lg:overflow-y-auto lg:border-r lg:py-6">
        <div className="px-2"><Logo /></div>
        <nav aria-label="Dashboard" className="mt-3 flex gap-1 overflow-x-auto lg:mt-8 lg:flex-col">
          {live.map(({ id, name, icon: Icon, path }) => (
            <NavLink key={id} to={path} end={path === '/dashboard'} className={({ isActive }) => `${item} ${isActive ? 'bg-turmeric text-forest' : 'hover:bg-cream/10'}`}><Icon aria-hidden="true" className="size-5" />{name}</NavLink>
          ))}
          <NavLink to="/" className={`${item} hover:bg-cream/10`}><Home aria-hidden="true" className="size-5" />Home page</NavLink>
          <button type="button" onClick={() => logout().catch((e) => setLogoutError(e.message))} className={`${item} hover:bg-cream/10 max-lg:absolute max-lg:top-4 max-lg:right-3`}><LogOut aria-hidden="true" className="size-5" />Log out</button>
        </nav>
        {logoutError && <p role="alert" className="px-4 py-2 text-sm text-saffron">You are still logged in. {logoutError}</p>}
        {upcoming.length > 0 && (
          <div className="mt-8 hidden border-t border-cream/15 pt-6 lg:block">
            <h2 className="px-4 text-sm text-cream/75">Coming next</h2>
            <ul className="mt-2">{upcoming.map(({ id, name, icon: Icon, phase }) => <li key={id} className={`${item} text-cream/75`}><Icon aria-hidden="true" className="size-5" /><span className="flex-1">{name}</span><span aria-label={`Phase ${phase}`}>P{phase}</span></li>)}</ul>
          </div>
        )}
      </aside>
      <main id="main" className="px-5 py-8 sm:px-8 lg:px-10"><Outlet /><CompareTray /></main>
    </div>
  )
}
