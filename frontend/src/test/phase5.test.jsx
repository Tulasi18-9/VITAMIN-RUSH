import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'
import { todayIndex, weekStart } from '../utils/week'
import { asha, failure, fakeServer, open, slow } from './helpers'

const food = (id, name, more) => ({ id, name, aliases: [], category: 'grains', diet: 'vegan', cost_level: 1, serving_grams: 120, serving_label: '3 idlis', image_url: null, source_name: 'USDA', fortified: [], conflict: null, per_100g: { energy: 100, protein: 5 }, ...more })
const idli = food(1, 'Idli')
const dosa = food(2, 'Dosa, plain', { conflict: 'Contains or may contain mustard, which you avoid' })
const totals = [{ nutrient: 'energy', amount: 120, partial: false, high: false }, { nutrient: 'calcium', amount: 30, partial: true, high: false }]
const week = weekStart()
const plan = (first) => ({
  id: 'p1', week_start: week, foods: [idli, dosa], notes: ['Not a medical diet.'],
  days: Array.from({ length: 7 }, (_, day) => ({ day, date: week, totals, meals: ['breakfast', 'lunch', 'snack', 'dinner'].map((slot, i) => ({ slot, items: [{ id: day * 10 + i + 1, food_id: i ? 1 : first, grams: 120 }] })) })),
  grocery: [{ id: 5, section: 'Rice, flour and grains', name: 'White rice', portions: 3, grams: null, bought: false }],
})
const meta = { nutrients: [{ id: 'energy', label: 'Calories', unit: 'kcal', daily_value: null, group: 'main' }], categories: [], daily_value_note: 'A general guide.' }

let server
let calls
beforeEach(() => {
  ({ server, calls } = fakeServer({ 'GET /auth/session': { user: asha }, 'GET /profile/me': { diet: 'vegan' }, [`GET /meals/weekly?week_start=${week}`]: { plan: null }, 'GET /foods/meta': meta, 'GET /assistant/sessions': [] }))
})
const called = (key) => calls.filter((c) => c.key === key)

test('weeks start on Monday, even on a Sunday or across a year', () => {
  expect(weekStart(0, new Date(2027, 0, 3))).toBe('2026-12-28')
  expect(weekStart(1, new Date(2026, 11, 28))).toBe('2027-01-04')
  expect(todayIndex(new Date(2027, 0, 3))).toBe(6)
})

test('a week is planned and a meal is replaced', async () => {
  server['POST /meals/generate'] = plan(1)
  server['POST /meals/replace'] = plan(2)
  open('/planner')
  await userEvent.click(await screen.findByRole('button', { name: 'Plan this week' }, slow))
  const breakfast = await screen.findByRole('region', { name: 'Breakfast' })
  expect(called('POST /meals/generate')[0].sent).toEqual({ week_start: week })
  expect(within(breakfast).getByRole('link', { name: 'Idli' })).toBeInTheDocument()
  expect(screen.getByRole('region', { name: 'Day total' })).toHaveTextContent('at least 30 mg')
  await userEvent.click(within(breakfast).getByRole('button', { name: 'Different breakfast' }))
  expect(await within(breakfast).findByText(/mustard, which you avoid/)).toBeInTheDocument()
  expect(called('POST /meals/replace')[0].sent).toEqual({ plan_id: 'p1', day: todayIndex(), slot: 'breakfast' })
  // A whole new plan needs a second click.
  await userEvent.click(screen.getByRole('button', { name: 'Make a new plan' }))
  expect(called('POST /meals/generate')).toHaveLength(1)
  await userEvent.click(screen.getByRole('button', { name: 'Yes, replace them' }))
  expect(called('POST /meals/generate')).toHaveLength(2)
})

test('the planner shows sized portions and the daily guide', async () => {
  const saved = plan(1)
  saved.days.forEach((d) => { d.meals[0].items[0].grams = 180 })
  server[`GET /meals/weekly?week_start=${week}`] = { plan: saved }
  server['GET /profile/me'] = { diet: 'vegan', guide: { energy_low: 1650, energy_high: 2050, protein: 46, calcium: 1000, iron: 29 } }
  open('/planner')
  expect(await screen.findByText('1.5 × 3 idlis (180 g)', {}, slow)).toBeInTheDocument()
  expect(screen.getAllByText('3 idlis (120 g)')).toHaveLength(3)
  expect(screen.getByText(/1,650 to 2,050 kcal. This day is below it/)).toBeInTheDocument()
})

test('the grocery list can be ticked and added to', async () => {
  const saved = plan(1)
  server[`GET /meals/weekly?week_start=${week}`] = { plan: saved }
  server['PATCH /grocery/5'] = failure(500, 'Something went wrong.')
  server['POST /grocery'] = [201, { ...saved, grocery: [...saved.grocery, { id: 6, section: 'Other', name: 'Soap', portions: null, grams: null, bought: false }] }]
  server['DELETE /grocery/6'] = [204, null]
  open('/planner')
  await userEvent.click(await screen.findByRole('button', { name: 'Grocery list' }, slow))
  const rice = screen.getByRole('checkbox', { name: /White rice/ })
  await userEvent.click(rice)
  expect(await screen.findByRole('alert')).toHaveTextContent('Something went wrong.')
  expect(rice).not.toBeChecked()
  server['PATCH /grocery/5'] = [204, null]
  await userEvent.click(rice)
  expect(rice).toBeChecked()
  await userEvent.type(screen.getByLabelText('Add something else'), 'Soap{Enter}')
  expect(await screen.findByText('Added by you')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'Remove Soap' }))
  await waitFor(() => expect(screen.queryByText('Soap')).toBeNull())
})

test('planning asks for a diet first', async () => {
  server['GET /profile/me'] = { diet: null }
  open('/planner')
  expect(await screen.findByText('First, tell us your diet', {}, slow)).toBeInTheDocument()
})

test('the assistant answers, keeps a failed question and deletes a chat', async () => {
  server['POST /assistant/chat'] = failure(429, 'Try again in 5 seconds.')
  open('/assistant')
  const input = await screen.findByLabelText('Your question', {}, slow)
  await userEvent.type(input, 'protein in rajma{Enter}')
  expect(await screen.findByRole('alert')).toHaveTextContent('Try again in 5 seconds.')
  expect(input).toHaveValue('protein in rajma')
  server['POST /assistant/chat'] = { session_id: 'c1', question: { id: 1, role: 'user', text: 'protein in rajma', source: null, links: [] }, answer: { id: 2, role: 'assistant', text: 'Rajma has 13 g.', source: 'rules', links: [{ label: 'Rajma', path: '/foods/9' }] } }
  await userEvent.click(screen.getByRole('button', { name: 'Send' }))
  expect(await screen.findByText('Rajma has 13 g.')).toBeInTheDocument()
  expect(screen.getByRole('link', { name: 'Rajma' })).toHaveAttribute('href', '/foods/9')
  expect(called('POST /assistant/chat').at(-1).sent).toEqual({ message: 'protein in rajma', session_id: null })
  server['DELETE /assistant/sessions/c1'] = [204, null]
  await userEvent.click(screen.getByRole('button', { name: 'Delete this chat' }))
  await waitFor(() => expect(screen.queryByText('Rajma has 13 g.')).toBeNull())
})

test('a photo is only a suggestion until the person confirms it', async () => {
  vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: () => 'blob:x', revokeObjectURL: () => {} }))
  server['POST /scanner/analyze'] = { sure: false, guesses: [{ label: 'Idli', confidence: 0.31, exact: true, foods: [idli] }, { label: 'Gulab jamun', confidence: 0.2, exact: false, foods: [] }] }
  open('/scanner')
  const photo = new File(['x'], 'lunch.jpg', { type: 'image/jpeg' })
  await userEvent.upload(await screen.findByLabelText(/Take or choose a photo/, {}, slow), photo)
  expect(await screen.findByText('We are not sure. Is it one of these?')).toBeInTheDocument()
  expect(screen.getByText('We have no nutrition data for this dish.')).toBeInTheDocument()
  expect(screen.queryByLabelText('Portion in grams')).toBeNull()
  await userEvent.click(screen.getByRole('button', { name: 'Yes, use Idli' }))
  expect(screen.getByRole('region', { name: 'Energy and main nutrients' })).toHaveTextContent('120 kcal')
  await userEvent.click(screen.getByRole('button', { name: '100 g' }))
  expect(screen.getByRole('region', { name: 'Energy and main nutrients' })).toHaveTextContent('100 kcal')
})

test('a scan that fails still allows searching by name', async () => {
  vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: () => 'blob:x', revokeObjectURL: () => {} }))
  server['POST /scanner/analyze'] = failure(503, 'Photo recognition is not available on this server.')
  server['GET /foods/suggestions?q=idli'] = [{ id: 1, name: 'Idli', matched: 'Idli' }]
  server['GET /foods/1'] = idli
  open('/scanner')
  await userEvent.upload(await screen.findByLabelText(/Take or choose a photo/, {}, slow), new File(['x'], 'a.png', { type: 'image/png' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('not available')
  await userEvent.type(screen.getByRole('combobox'), 'idli')
  await userEvent.click(await screen.findByRole('option', { name: 'Idli' }))
  expect(await screen.findByLabelText('Portion in grams')).toHaveValue(120)
})
