import { request } from './api'

export const getProfile = (signal) => request('/profile/me', { signal })
export const saveProfile = (body) => request('/profile/me', { method: 'PUT', body })
