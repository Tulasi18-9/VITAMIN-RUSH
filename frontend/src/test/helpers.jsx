import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { vi } from 'vitest'
import App from '../App'
import { AuthProvider } from '../context/AuthContext'

export const slow = { timeout: 5000 }
export const asha = { id: '1', email: 'asha@example.com', full_name: 'Asha Rao', profile_complete: true }
export const open = (path = '/') => render(<MemoryRouter initialEntries={[path]}><AuthProvider><App /></AuthProvider></MemoryRouter>)
export const failure = (status, message, details = []) => [status, { error: { code: 'x', message, details } }]

/** Fake server. Each route is a body, a [status, body] pair, an Error, or a function of the request body. */
export function fakeServer(routes) {
  const server = { 'GET /auth/session': { user: null }, 'GET /health/ready': { status: 'ready', database: 'connected', schema_revision: '0004' }, ...routes }
  const calls = []
  vi.stubGlobal('fetch', async (url, { method, body }) => {
    const key = `${method} ${url.replace('/api/v1', '')}`
    const sent = body instanceof Blob ? body : body && JSON.parse(body)
    calls.push({ key, sent })
    let answer = server[key]
    if (typeof answer === 'function') answer = answer(sent)
    if (answer instanceof Error) throw answer
    if (answer === undefined) throw new Error(`No fake route for ${key}`)
    const [status, data] = Array.isArray(answer) && typeof answer[0] === 'number' ? answer : [200, answer]
    return new Response(status === 204 ? null : JSON.stringify(data), { status })
  })
  return { server, calls }
}
