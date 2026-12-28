import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { onSessionExpired } from '../services/api'
import * as authApi from '../services/auth'

const AuthContext = createContext(null)

/** status is loading, guest, member or error (the server could not be asked). */
export function AuthProvider({ children }) {
  const [{ status, user }, setState] = useState({ status: 'loading', user: null })
  const [attempt, setAttempt] = useState(0)
  const setUser = useCallback((next) => setState({ status: next ? 'member' : 'guest', user: next }), [])

  useEffect(() => {
    const controller = new AbortController()
    authApi.getSession(controller.signal)
      .then((data) => setUser(data.user))
      .catch((error) => error.name !== 'AbortError' && setState({ status: 'error', user: null }))
    return () => controller.abort()
  }, [attempt, setUser])

  useEffect(() => onSessionExpired(() => setUser(null)), [setUser])

  const value = useMemo(() => ({
    status,
    user,
    setUser,
    login: async (values) => setUser(await authApi.login(values)),
    register: async (values) => setUser(await authApi.register(values)),
    logout: async () => { await authApi.logout(); setUser(null) },
    retry: () => { setState({ status: 'loading', user: null }); setAttempt((n) => n + 1) },
  }), [status, user, setUser])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
