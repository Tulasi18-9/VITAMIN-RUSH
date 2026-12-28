import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import Loader from '../common/Loader'
import LoadError from '../common/LoadError'

export function MembersOnly() {
  const { status, retry } = useAuth()
  const { pathname } = useLocation()
  if (status === 'loading') return <Loader />
  if (status === 'error') return <div className="grid min-h-dvh place-content-center p-5"><LoadError message="Cannot reach the server. Check that it is running and try again." onRetry={retry} /></div>
  return status === 'member' ? <Outlet /> : <Navigate to="/login" replace state={{ from: pathname }} />
}

/** Sends people who are logged in onwards: new accounts to their profile, others where they were going. */
export function GuestsOnly() {
  const { status, user } = useAuth()
  const { pathname, state } = useLocation()
  if (status === 'loading') return <Loader />
  if (status !== 'member') return <Outlet />
  if (pathname === '/register' && !user.profile_complete) return <Navigate to="/profile" replace />
  return <Navigate to={state?.from ?? (user.profile_complete ? '/dashboard' : '/profile')} replace />
}
