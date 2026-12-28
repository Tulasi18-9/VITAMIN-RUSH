import { request } from './api'

export const analyzePhoto = (file, signal) => request('/scanner/analyze', { method: 'POST', body: file, signal })
