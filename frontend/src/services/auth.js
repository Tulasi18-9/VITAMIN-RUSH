import { request } from './api'

export const getSession = (signal) => request('/auth/session', { signal })
export const login = (body) => request('/auth/login', { method: 'POST', body })
export const register = (body) => request('/auth/register', { method: 'POST', body })
export const logout = () => request('/auth/logout', { method: 'POST' })
