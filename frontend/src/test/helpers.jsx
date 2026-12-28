import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { vi } from 'vitest'
import App from '../App'
import { AuthProvider } from '../context/AuthContext'
import { addDays, today, weekStart } from '../utils/week'

export const slow = { timeout: 5000 }
export const asha = { id: '1', email: 'asha@example.com', full_name: 'Asha Rao', profile_complete: true }
export const open = (path = '/') => render(<MemoryRouter initialEntries={[path]}><AuthProvider><App /></AuthProvider></MemoryRouter>)
export const failure = (status, message, details = []) => [status, { error: { code: 'x', message, details } }]

const now = today()
export const emptyDay = { date: now, items: [], foods: [], totals: [], water: [], water_ml: 0, water_goal_ml: null, habits: [] }
export const emptyWeek = { week_start: weekStart(), days: Array.from({ length: 7 }, (_, i) => ({ date: addDays(weekStart(), i), slots: [], totals: [], water_ml: null, habits: [] })), averages: [], water_average_ml: null, water_days: 0, water_goal_ml: null, foods: [], streaks: [] }
export const dayKey = `GET /tracking/day?date=${now}`
export const weekKey = `GET /analytics/weekly?week_start=${weekStart()}&today=${now}`
export const planKey = `GET /meals/weekly?week_start=${weekStart()}`

/** Fake server. Each route is a body, a [status, body] pair, an Error, or a function of the request body. */
export function fakeServer(routes) {
  const server = { 'GET /auth/session': { user: null }, [dayKey]: emptyDay, [weekKey]: emptyWeek, [planKey]: { plan: null }, ...routes }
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
