import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { expect, test, vi } from 'vitest'
import App from '../App'
import { modules } from '../utils/modules'

const open = (path = '/') => render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>)
const reply = (body, status = 200) => vi.fn(async () => new Response(JSON.stringify(body), { status }))
const ready = { status: 'ready', database: 'connected', schema_revision: '0001' }

test('every in-page link on the landing page has a target', () => {
  const { container } = open()
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Your Nutrition. Your Intelligence. Your Health.')
  const anchors = [...container.querySelectorAll('a[href*="#"]')].map((a) => a.getAttribute('href').split('#')[1])
  expect(anchors.length).toBeGreaterThan(5)
  for (const id of anchors) expect(container.querySelector(`#${id}`), id).not.toBeNull()
})

test('Get Started opens the dashboard with live status and no invented numbers', async () => {
  vi.stubGlobal('fetch', reply(ready))
  open()
  await userEvent.click(within(screen.getByRole('main')).getByRole('link', { name: 'Get Started' }))
  expect(await screen.findByText('Everything is connected', {}, { timeout: 5000 })).toBeInTheDocument()
  expect(screen.getByText('Version 0001')).toBeInTheDocument()
  expect(screen.getAllByText('Nothing logged yet')).toHaveLength(4)
})

test('dashboard explains an offline server and recovers on retry', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValueOnce(new TypeError('down')).mockRejectedValueOnce(new TypeError('down')))
  open('/dashboard')
  expect(await screen.findByText('The server is offline', {}, { timeout: 5000 })).toBeInTheDocument()
  expect(screen.getByRole('alert')).toHaveTextContent('Cannot reach the server')
  vi.stubGlobal('fetch', reply(ready))
  await userEvent.click(screen.getByRole('button', { name: 'Check connection again' }))
  expect(await screen.findByText('Everything is connected')).toBeInTheDocument()
})

test('dashboard distinguishes a database problem from an offline server', async () => {
  vi.stubGlobal('fetch', reply({ status: 'unavailable', database: 'unreachable', schema_revision: null }, 503))
  open('/dashboard')
  expect(await screen.findByText('The database needs attention', {}, { timeout: 5000 })).toBeInTheDocument()
  expect(screen.getByText('Online')).toBeInTheDocument()
})

test('unfinished modules are never links in the dashboard', async () => {
  vi.stubGlobal('fetch', reply(ready))
  open('/dashboard')
  await screen.findByText('Everything is connected', {}, { timeout: 5000 })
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
