import { request } from './api'

const url = (id) => `/reports/${encodeURIComponent(id)}`

export const listReports = (signal) => request('/reports', { signal })
export const getProgress = (signal) => request('/reports/progress', { signal })
export const uploadReport = (file, signal) => request('/reports/upload', { method: 'POST', body: file, signal })
export const getReport = (id, signal) => request(url(id), { signal })
export const getReportFoods = (id, signal) => request(`${url(id)}/foods`, { signal })
export const saveReport = (id, body) => request(url(id), { method: 'PUT', body })
export const deleteReport = (id) => request(url(id), { method: 'DELETE' })
export const getLabTests = (signal) => request('/reports/tests', { signal })
