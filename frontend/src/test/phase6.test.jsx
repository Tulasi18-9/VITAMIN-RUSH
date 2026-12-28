import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test } from 'vitest'
import { slotNow } from '../utils/tracking'
import { addDays, mondayOf, today, weekStart } from '../utils/week'
import { asha, dayKey, emptyDay, emptyWeek, failure, fakeServer, open, slow, weekKey } from './helpers'

const dal = { id: 7, name: 'Dal', aliases: [], category: 'dishes', diet: 'vegan', cost_level: 1, serving_grams: 200, serving_label: '1 bowl', image_url: null, source_name: 'USDA', source_url: 'https://fdc.nal.usda.gov', source_note: '', description: 'Dal', allergens: [], allergen_note: '', fortified: [], conflict: null, per_100g: { energy: 100, protein: 5 } }
const units = { energy: ['Calories', 'kcal', null], protein: ['Protein', 'g', 50], carbs: ['Carbohydrates', 'g', 275], fat: ['Fat', 'g', 78], fibre: ['Fibre', 'g', 28], iron: ['Iron', 'mg', 18], calcium: ['Calcium', 'mg', 1300] }
const meta = { nutrients: Object.entries(units).map(([id, [label, unit, daily_value]]) => ({ id, label, unit, daily_value, group: 'main' })), categories: [], daily_value_note: 'A general guide.' }
const totals = (energy, protein) => [{ nutrient: 'energy', amount: energy, partial: false, high: false }, { nutrient: 'protein', amount: protein, partial: true, high: false }]
const ate = (grams) => ({ ...emptyDay, foods: [dal], items: [{ id: 1, slot: 'lunch', food_id: 7, grams }], totals: totals(grams, grams / 20) })
const plan = { plan: { foods: [{ ...dal }], days: [{ date: today(), meals: [{ slot: 'dinner', items: [{ id: 3, food_id: 7, grams: 200 }] }] }] } }

let server
let calls
beforeEach(() => {
  ({ server, calls } = fakeServer({ 'GET /auth/session': { user: asha }, 'GET /foods/meta': meta, [`GET /meals/weekly?week_start=${weekStart()}`]: { plan: null }, 'GET /foods/7': dal, 'GET /foods/suggestions?q=dal': [{ id: 7, name: 'Dal', matched: 'Dal' }] }))
})
const called = (key) => calls.filter((c) => c.key === key)

test('dates move across months and meals follow the clock', () => {
  expect(addDays('2026-12-31', 1)).toBe('2027-01-01')
  expect(mondayOf('2027-01-03')).toBe('2026-12-28')
  expect([8, 13, 17, 21].map(slotNow)).toEqual(['breakfast', 'lunch', 'snack', 'dinner'])
})

test('a food is searched, logged, corrected and removed', async () => {
  server['POST /tracking/meals'] = failure(500, 'Something went wrong.')
  open('/tracking')
  const lunch = await screen.findByRole('region', { name: 'Lunch' }, slow)
  await userEvent.click(within(lunch).getByRole('button', { name: /Add food/ }))
  await userEvent.type(within(lunch).getByRole('combobox'), 'dal')
  await userEvent.click(await within(lunch).findByRole('option', { name: 'Dal' }))
  await userEvent.click(await within(lunch).findByRole('button', { name: 'Add 200 g' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Something went wrong.')
  server['POST /tracking/meals'] = [201, ate(200)]
  await userEvent.click(within(lunch).getByRole('button', { name: 'Add 200 g' }))
  expect(await within(lunch).findByText('200 g, 200 kcal')).toBeInTheDocument()
  expect(called('POST /tracking/meals').at(-1).sent).toEqual({ date: today(), slot: 'lunch', items: [{ food_id: 7, grams: 200 }] })
  const total = screen.getByRole('region', { name: 'Day total' })
  expect(total).toHaveTextContent('at least 10 g')
  expect(total).toHaveTextContent('20% of 50 g')
  server['PATCH /tracking/meals/1'] = ate(100)
  await userEvent.click(within(lunch).getByRole('button', { name: /^Edit/ }))
  const grams = within(lunch).getByLabelText('Portion in grams')
  await userEvent.clear(grams)
  await userEvent.type(grams, '100')
  await userEvent.click(within(lunch).getByRole('button', { name: 'Save 100 g' }))
  expect(await within(lunch).findByText('100 g, 100 kcal')).toBeInTheDocument()
  server['DELETE /tracking/meals/1'] = emptyDay
  await userEvent.click(within(lunch).getByRole('button', { name: 'Remove Dal' }))
  expect(await within(lunch).findByText('Nothing logged yet')).toBeInTheDocument()
})

test('eating is compared with the daily guide when there is one', async () => {
  server[dayKey] = ate(200)
  server['GET /profile/me'] = { guide: { energy_low: 1650, energy_high: 2050, protein: 40, calcium: 1000, iron: 29 } }
  open('/tracking')
  const total = await screen.findByRole('region', { name: 'Day total' }, slow)
  expect(total).toHaveTextContent('guide: 1,650 to 2,050 kcal')
  expect(total).toHaveTextContent('25% of 40 g')
})

test('a planned meal is logged only when the person says so', async () => {
  server[`GET /meals/weekly?week_start=${weekStart()}`] = plan
  server['POST /tracking/meals'] = [201, { ...ate(200), items: [{ id: 1, slot: 'dinner', food_id: 7, grams: 200 }] }]
  open('/tracking')
  const dinner = await screen.findByRole('region', { name: 'Dinner' }, slow)
  expect(called('POST /tracking/meals')).toHaveLength(0)
  await userEvent.click(within(dinner).getByRole('button', { name: 'I ate this' }))
  await waitFor(() => expect(within(dinner).queryByText('On your plan')).toBeNull())
  expect(called('POST /tracking/meals')[0].sent).toEqual({ date: today(), slot: 'dinner', items: [{ food_id: 7, grams: 200 }] })
})

test('water, its goal and habits are saved, even when the plan cannot load', async () => {
  server[`GET /meals/weekly?week_start=${weekStart()}`] = failure(500, 'No plan.')
  const drank = { ...emptyDay, water: [{ id: 4, ml: 250 }], water_ml: 250 }
  server['POST /tracking/water'] = [201, drank]
  server['DELETE /tracking/water/4'] = emptyDay
  server['PUT /tracking/goals'] = [204, null]
  server['PUT /tracking/habits'] = { ...drank, habits: ['ate_fruit'] }
  open('/tracking')
  const water = await screen.findByRole('region', { name: 'Water' }, slow)
  expect(water).toHaveTextContent('None logged')
  await userEvent.click(within(water).getByRole('button', { name: 'Set a goal' }))
  await userEvent.type(within(water).getByLabelText('Your daily water goal in ml'), '50{Enter}')
  expect(within(water).getByRole('alert')).toHaveTextContent('500 to 5000')
  await userEvent.type(within(water).getByLabelText('Your daily water goal in ml'), '0{Enter}')
  expect(await within(water).findByText('Your goal is 500 ml')).toBeInTheDocument()
  await userEvent.click(within(water).getByRole('button', { name: 'Glass, 250 ml' }))
  expect(await within(water).findByText('250 ml')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('checkbox', { name: 'Ate fruit' }))
  await waitFor(() => expect(screen.getByRole('checkbox', { name: 'Ate fruit' })).toBeChecked())
  await userEvent.click(within(water).getByRole('button', { name: 'Undo last 250 ml' }))
  expect(await within(water).findByText('None logged')).toBeInTheDocument()
})

test('the week shows only what was logged', async () => {
  const days = emptyWeek.days.map((d, i) => (i ? d : { ...d, slots: ['lunch'], totals: totals(200, 10), water_ml: 750, habits: ['ate_fruit'] }))
  server[weekKey] = { ...emptyWeek, days, averages: totals(200, 10).map((t) => ({ ...t, days: 1 })), water_average_ml: 750, water_days: 1, foods: [{ food_id: 7, name: 'Dal', times: 1, grams: 200 }], streaks: [{ id: 'food', current: 1, best: 3 }] }
  open('/tracking?view=week')
  expect(await screen.findByRole('region', { name: 'Daily average' }, slow)).toHaveTextContent('Food logged on 1 of 7 days')
  await userEvent.click(screen.getByText('See these numbers as a table'))
  const table = screen.getByRole('columnheader', { name: 'Day' }).closest('table')
  const [, first, second] = within(table).getAllByRole('row')
  expect(first).toHaveTextContent('200 kcal')
  expect(first).toHaveTextContent('750 ml')
  expect(within(second).getAllByText('Nothing logged')).toHaveLength(8)
  await userEvent.click(screen.getByRole('button', { name: 'Protein' }))
  expect(screen.getByText('Dashed line: general daily value, 50 g')).toBeInTheDocument()
  expect(screen.getByRole('region', { name: 'Streaks' })).toHaveTextContent('Logged food1 day best 3')
})

test('an empty week draws no chart', async () => {
  open('/tracking?view=week')
  expect(await screen.findByText('Nothing logged this week', {}, slow)).toBeInTheDocument()
  expect(screen.queryByText('See these numbers as a table')).toBeNull()
})

test('a date in the address that is wrong or in the future shows today', async () => {
  open('/tracking?date=2099-01-01')
  expect(await screen.findByText('Today', {}, slow)).toBeInTheDocument()
  expect(await screen.findByRole('region', { name: 'Lunch' })).toBeInTheDocument()
  expect(called(dayKey)).toHaveLength(1)
})

test('a food page adds its portion to today', async () => {
  server['GET /foods/7/swaps'] = { food: dal, focus: [], swaps: [], notes: [] }
  server['POST /tracking/meals'] = [201, ate(200)]
  open('/foods/7')
  await userEvent.selectOptions(await screen.findByLabelText('Did you eat this today?', {}, slow), 'dinner')
  await userEvent.click(screen.getByRole('button', { name: 'Add to today' }))
  expect(await screen.findByText(/Added 200 g to today's dinner/)).toBeInTheDocument()
  expect(called('POST /tracking/meals')[0].sent.slot).toBe('dinner')
})

test('the dashboard shows real numbers from today', async () => {
  server[dayKey] = { ...ate(200), water: [{ id: 1, ml: 1500 }], water_ml: 1500 }
  open('/dashboard')
  const now = await screen.findByRole('region', { name: 'Today' }, slow)
  expect(now).toHaveTextContent('200 kcal')
  expect(now).toHaveTextContent('1.5 litres')
  expect(within(now).getAllByText('Nothing logged yet')).toHaveLength(1)
})
