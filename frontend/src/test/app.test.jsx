import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, expect, test, vi } from 'vitest'
import App from '../App'
import { AuthProvider } from '../context/AuthContext'
import { modules } from '../utils/modules'

const open = (path = '/') => render(<MemoryRouter initialEntries={[path]}><AuthProvider><App /></AuthProvider></MemoryRouter>)
const asha = { id: '1', email: 'asha@example.com', full_name: 'Asha Rao', profile_complete: true }
const emptyProfile = { full_name: 'Asha Rao', email: asha.email, age: null, diet: null, activity_level: null, weekly_budget_inr: null, allergies: [], restrictions: [], goals: [], is_complete: false }
const slow = { timeout: 5000 }

/** Fake server. Each route is a body, a [status, body] pair, an Error, or a function of the request body. */
let server
let calls
beforeEach(() => {
  calls = []
  server = {
    'GET /auth/session': { user: null },
    'GET /health/ready': { status: 'ready', database: 'connected', schema_revision: '0002' },
  }
  vi.stubGlobal('fetch', async (url, { method, body }) => {
    const key = `${method} ${url.replace('/api/v1', '')}`
    const sent = body && JSON.parse(body)
    calls.push({ key, sent })
    let answer = server[key]
    if (typeof answer === 'function') answer = answer(sent)
    if (answer instanceof Error) throw answer
    if (answer === undefined) throw new Error(`No fake route for ${key}`)
    const [status, data] = Array.isArray(answer) ? answer : [200, answer]
    return new Response(status === 204 ? null : JSON.stringify(data), { status })
  })
})
const failure = (status, message, details = []) => [status, { error: { code: 'x', message, details } }]

test('every in-page link on the landing page has a target', () => {
  const { container } = open()
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Your Nutrition. Your Intelligence. Your Health.')
  const anchors = [...container.querySelectorAll('a[href*="#"]')].map((a) => a.getAttribute('href').split('#')[1])
  expect(anchors.length).toBeGreaterThan(5)
  for (const id of anchors) expect(container.querySelector(`#${id}`), id).not.toBeNull()
})

test('a new person registers, fills in a profile and reaches the dashboard', async () => {
  server['POST /auth/register'] = { ...asha, profile_complete: false }
  server['GET /profile/me'] = emptyProfile
  server['PUT /profile/me'] = (sent) => ({ ...emptyProfile, ...sent, is_complete: true })
  open()
  await userEvent.click(within(screen.getByRole('main')).getAllByRole('link', { name: 'Get Started' })[0])
  await userEvent.type(await screen.findByLabelText('Your name', {}, slow), 'Asha Rao')
  await userEvent.type(screen.getByLabelText('Email'), 'asha@example.com')
  await userEvent.type(screen.getByLabelText('Password'), 'mango-lassi-42')
  await userEvent.click(screen.getByRole('button', { name: 'Create account' }))

  await userEvent.type(await screen.findByLabelText('Age', {}, slow), '29')
  await userEvent.click(screen.getByRole('radio', { name: 'Vegetarian' }))
  await userEvent.click(screen.getByRole('checkbox', { name: 'Peanut' }))
  await userEvent.type(screen.getByLabelText('Add another allergy'), ' Kiwi {Enter}')
  await userEvent.click(screen.getByRole('checkbox', { name: 'More protein' }))
  await userEvent.click(screen.getByRole('button', { name: 'Save profile' }))
  expect(await screen.findByText('Profile saved')).toBeInTheDocument()
  expect(calls.at(-1).sent).toEqual({ full_name: 'Asha Rao', age: 29, diet: 'vegetarian', activity_level: null, weekly_budget_inr: null, allergies: ['peanut', 'kiwi'], restrictions: [], goals: ['more_protein'] })

  await userEvent.click(screen.getByRole('link', { name: 'Overview' }))
  expect(await screen.findByRole('heading', { level: 1, name: /, Asha$/ }, slow)).toBeInTheDocument()
  expect(screen.queryByText('Finish your profile')).toBeNull()
  expect(screen.getAllByText('Nothing logged yet')).toHaveLength(4)
})

test('protected pages ask for login, then return there', async () => {
  server['POST /auth/login'] = asha
  server['GET /profile/me'] = emptyProfile
  open('/profile')
  await userEvent.type(await screen.findByLabelText('Email', {}, slow), 'asha@example.com')
  await userEvent.type(screen.getByLabelText('Password'), 'mango-lassi-42{Enter}')
  expect(await screen.findByRole('heading', { name: 'Your profile' }, slow)).toBeInTheDocument()
})

test('signing up after opening a protected page still starts with the profile', async () => {
  server['POST /auth/register'] = { ...asha, profile_complete: false }
  server['GET /profile/me'] = emptyProfile
  open('/dashboard')
  await userEvent.click(await screen.findByRole('link', { name: 'Create an account' }, slow))
  await userEvent.type(await screen.findByLabelText('Your name', {}, slow), 'Asha')
  await userEvent.type(screen.getByLabelText('Email'), 'a@example.com')
  await userEvent.type(screen.getByLabelText('Password'), 'mango-lassi-42{Enter}')
  expect(await screen.findByRole('heading', { name: 'Tell us how you eat' }, slow)).toBeInTheDocument()
})

test('forms explain mistakes before and after sending', async () => {
  server['POST /auth/register'] = failure(422, 'Some fields are not valid.', [{ field: 'body.email', message: 'Value error, That email is not accepted' }])
  open('/register')
  await userEvent.click(await screen.findByRole('button', { name: 'Create account' }, slow))
  expect(await screen.findByText('Use at least 10 characters')).toBeInTheDocument()
  expect(screen.getByLabelText('Your name')).toHaveFocus()
  expect(calls.some((c) => c.key.startsWith('POST'))).toBe(false)
  await userEvent.type(screen.getByLabelText('Your name'), 'Asha')
  await userEvent.type(screen.getByLabelText('Email'), 'a@example.com')
  await userEvent.type(screen.getByLabelText('Password'), 'mango-lassi-42{Enter}')
  expect(await screen.findByText('That email is not accepted')).toBeInTheDocument()
})

test('a wrong password shows the server message', async () => {
  server['POST /auth/login'] = failure(401, 'That email and password do not match.')
  open('/login')
  await userEvent.type(await screen.findByLabelText('Email', {}, slow), 'a@example.com')
  await userEvent.type(screen.getByLabelText('Password'), 'nope{Enter}')
  expect(await screen.findByRole('alert')).toHaveTextContent('do not match')
})

test('logging out leaves the dashboard, and a failed logout says so', async () => {
  server['GET /auth/session'] = { user: asha }
  server['POST /auth/logout'] = new TypeError('down')
  open('/dashboard')
  await userEvent.click(await screen.findByRole('button', { name: 'Log out' }, slow))
  expect(await screen.findByText(/You are still logged in/)).toBeInTheDocument()
  server['POST /auth/logout'] = [204, null]
  await userEvent.click(screen.getByRole('button', { name: 'Log out' }))
  expect(await screen.findByRole('heading', { name: 'Welcome back' }, slow)).toBeInTheDocument()
})

test('an expired session returns to login', async () => {
  server['GET /auth/session'] = { user: asha }
  server['GET /profile/me'] = failure(401, 'Please log in to continue.')
  open('/profile')
  expect(await screen.findByRole('heading', { name: 'Welcome back' }, slow)).toBeInTheDocument()
})

test('an offline server is explained on protected pages and can be retried', async () => {
  server['GET /auth/session'] = new TypeError('down')
  open('/dashboard')
  expect(await screen.findByRole('alert', {}, slow)).toHaveTextContent('Cannot reach the server')
  server['GET /auth/session'] = { user: asha }
  await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
  expect(await screen.findByText('Everything is connected', {}, slow)).toBeInTheDocument()
})

test('dashboard distinguishes a database problem from an offline server', async () => {
  server['GET /auth/session'] = { user: asha }
  server['GET /health/ready'] = [503, { status: 'unavailable', database: 'unreachable', schema_revision: null }]
  open('/dashboard')
  expect(await screen.findByText('The database needs attention', {}, slow)).toBeInTheDocument()
  server['GET /health/ready'] = new TypeError('down')
  await userEvent.click(screen.getByRole('button', { name: 'Check connection again' }))
  expect(await screen.findByText('The server is offline')).toBeInTheDocument()
})

test('unfinished modules are never links in the dashboard', async () => {
  server['GET /auth/session'] = { user: asha }
  open('/dashboard')
  await screen.findByText('Everything is connected', {}, slow)
  expect(screen.getByRole('link', { name: 'Account and profile' })).toBeInTheDocument()
  for (const { name, path } of modules) if (!path) expect(screen.queryByRole('link', { name })).toBeNull()
})

test('nutrient explorer switches nutrient', async () => {
  open()
  await userEvent.click(screen.getByRole('button', { name: 'Vitamin C' }))
  expect(await screen.findByText('Amla')).toBeInTheDocument()
})

test('mobile menu opens and closes', async () => {
  open()
  await userEvent.click(screen.getByRole('button', { name: 'Open menu' }))
  const menu = screen.getByRole('navigation', { name: 'Mobile' })
  await userEvent.click(within(menu).getByRole('link', { name: 'FAQ' }))
  expect(screen.getByRole('button', { name: 'Open menu' })).toHaveAttribute('aria-expanded', 'false')
})

test('unknown addresses show the not-found page', () => {
  open('/missing')
  expect(screen.getByRole('heading', { name: 'This plate is empty' })).toBeInTheDocument()
})
