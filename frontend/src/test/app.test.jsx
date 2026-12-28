import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test } from 'vitest'
import { modules } from '../utils/modules'
import { asha, emptyDay, failure, fakeServer, open, planKey, slow } from './helpers'

const emptyProfile = { full_name: 'Asha Rao', email: asha.email, age: null, gender: null, weight_kg: null, height_cm: null, diet: null, activity_level: null, weekly_budget_inr: null, allergies: [], restrictions: [], goals: [], is_complete: false, guide: null, guide_note: 'Add your age to see your daily guide.' }

let server
let calls
beforeEach(() => { ({ server, calls } = fakeServer()) })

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
  server['PUT /profile/me'] = (sent) => ({ ...emptyProfile, ...sent, is_complete: true, guide: { energy_low: 1650, energy_high: 2050, protein: 46, calcium: 1000, iron: 29 }, guide_note: 'This is an estimate.' })
  open()
  await userEvent.click(within(screen.getByRole('main')).getAllByRole('link', { name: 'Get Started' })[0])
  await userEvent.type(await screen.findByLabelText('Your name', {}, slow), 'Asha Rao')
  await userEvent.type(screen.getByLabelText('Email'), 'asha@example.com')
  await userEvent.type(screen.getByLabelText('Password'), 'mango-lassi-42')
  await userEvent.click(screen.getByRole('button', { name: 'Create account' }))

  await userEvent.type(await screen.findByLabelText('Age', {}, slow), '29')
  expect(screen.getByText('Add your age to see your daily guide.')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('radio', { name: 'Female' }))
  await userEvent.type(screen.getByLabelText('Weight (kg)'), '55.5')
  await userEvent.type(screen.getByLabelText('Height (cm)'), '158')
  await userEvent.click(screen.getByRole('radio', { name: 'Vegetarian' }))
  await userEvent.click(screen.getByRole('checkbox', { name: 'Peanut' }))
  await userEvent.type(screen.getByLabelText('Add another allergy'), ' Kiwi {Enter}')
  await userEvent.click(screen.getByRole('checkbox', { name: 'More protein' }))
  await userEvent.click(screen.getByRole('button', { name: 'Save profile' }))
  expect(await screen.findByText('Profile saved')).toBeInTheDocument()
  expect(screen.getByRole('region', { name: 'Your daily guide' })).toHaveTextContent('1,650 to 2,050 kcal')
  expect(calls.at(-1).sent).toEqual({ full_name: 'Asha Rao', age: 29, gender: 'female', weight_kg: 55.5, height_cm: 158, diet: 'vegetarian', activity_level: null, weekly_budget_inr: null, allergies: ['peanut', 'kiwi'], restrictions: [], goals: ['more_protein'] })

  await userEvent.click(screen.getByRole('link', { name: 'Overview' }))
  expect(await screen.findByRole('heading', { level: 1, name: /, Asha$/ }, slow)).toBeInTheDocument()
  expect(screen.queryByText('Finish your profile')).toBeNull()
  expect(await screen.findAllByText('Nothing logged yet')).toHaveLength(4)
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
  expect(await screen.findByRole('region', { name: 'Streaks' }, slow)).toBeInTheDocument()
})

test('the dashboard shows the plan for today and links every module', async () => {
  server['GET /auth/session'] = { user: asha }
  server[planKey] = { plan: { foods: [{ id: 3, name: 'Upma' }], days: [{ date: emptyDay.date, meals: [{ slot: 'breakfast', items: [{ id: 1, food_id: 3 }] }, { slot: 'lunch', items: [] }] }] } }
  open('/dashboard')
  const plan = await screen.findByRole('region', { name: 'On your plan today' }, slow)
  expect(plan).toHaveTextContent('BreakfastUpma')
  expect(plan).not.toHaveTextContent('Lunch')
  for (const { name } of modules) expect(screen.getByRole('link', { name })).toBeInTheDocument()
})

test('a password is changed, and a wrong one is explained', async () => {
  server['GET /auth/session'] = { user: asha }
  server['GET /profile/me'] = emptyProfile
  server['PUT /auth/password'] = failure(403, 'That is not your current password.')
  open('/profile')
  await userEvent.type(await screen.findByLabelText('Current password', {}, slow), 'mango')
  await userEvent.type(screen.getByLabelText('New password'), 'short{Enter}')
  expect(await screen.findByText('Use at least 10 characters')).toBeInTheDocument()
  await userEvent.type(screen.getByLabelText('New password'), '-no-longer{Enter}')
  expect(await screen.findByText('That is not your current password.')).toBeInTheDocument()
  server['PUT /auth/password'] = asha
  await userEvent.click(screen.getByRole('button', { name: 'Change password' }))
  expect(await screen.findByText(/Password changed/)).toBeInTheDocument()
  expect(calls.at(-1).sent).toEqual({ current_password: 'mango', new_password: 'short-no-longer' })
})

test('an account is deleted only after the password', async () => {
  server['GET /auth/session'] = { user: asha }
  server['GET /profile/me'] = emptyProfile
  server['POST /auth/delete'] = [204, null]
  open('/profile')
  await userEvent.click(await screen.findByRole('button', { name: 'Delete my account' }, slow))
  await userEvent.click(screen.getByRole('button', { name: 'Delete everything' }))
  expect(screen.getByText('Enter your password')).toBeInTheDocument()
  expect(calls.some((c) => c.key === 'POST /auth/delete')).toBe(false)
  await userEvent.type(screen.getByLabelText('Enter your password to confirm'), 'mango-lassi-42{Enter}')
  await waitFor(() => expect(calls.at(-1)).toEqual({ key: 'POST /auth/delete', sent: { password: 'mango-lassi-42' } }))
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
