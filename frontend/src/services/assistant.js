import { request } from './api'

export const sendMessage = (message, sessionId) => request('/assistant/chat', { method: 'POST', body: { message, session_id: sessionId } })
export const listChats = (signal) => request('/assistant/sessions', { signal })
export const getChat = (id) => request(`/assistant/sessions/${encodeURIComponent(id)}`)
export const deleteChat = (id) => request(`/assistant/sessions/${encodeURIComponent(id)}`, { method: 'DELETE' })
