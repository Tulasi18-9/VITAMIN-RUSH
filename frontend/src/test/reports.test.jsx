import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'
import { chartScale, describeChange, sharedRange } from '../utils/reports'
import { addDays, today, weekStart } from '../utils/week'
import { asha, failure, fakeServer, open, planKey, slow } from './helpers'

const blank = { status: null, summary: null, about: null }
const iron = { test: 'iron', label: 'Iron', value: 45, unit: 'µg/dL', ref_low: 50, ref_high: 170, source_line: 'Iron 45 ug/dl 50-170', unclear: false, ...blank }
const vitaminD = { test: 'vitamin_d', label: 'Vitamin D (25-OH)', value: null, unit: 'ng/mL', ref_low: null, ref_high: null, source_line: 'Vitamin D 1l.2 ng/mL', unclear: true, ...blank }
const report = { id: 'r1', created_at: '2026-12-28T10:00:00Z', collected_on: '2026-03-12', checked: false, read_by: 'ocr', results: [iron, vitaminD], notes: [] }
const checked = { ...report, checked: true, notes: ['This is education, not a diagnosis.'], results: [{ ...iron, status: 'below', summary: 'Below the range printed on your report.', about: 'About iron.' }] }
const tests = [{ id: 'iron', label: 'Iron', units: ['µg/dL', 'µmol/L'] }, { id: 'vitamin_d', label: 'Vitamin D (25-OH)', units: ['ng/mL', 'nmol/L'] }, { id: 'zinc', label: 'Zinc', units: ['µg/dL'] }]
const pdf = new File(['%PDF-'], 'my report.pdf', { type: 'application/pdf' })

const none = { needs_diet: false, can_plan: false, groups: [], held: [], no_ideas: [], no_range: [], notes: [] }
const spinach = { id: 7, name: 'Spinach, cooked', category: 'greens', image_url: null }
const ironFoods = { ...none, notes: ['These are general food ideas, not a treatment.'], groups: [{ id: 'iron', title: 'Foods with iron', nutrient: 'iron', because: ['Iron is below the printed range'], tips: ['Add lemon.'], source: { name: 'NHS', url: 'https://www.nhs.uk/' }, items: [{ food: spinach, reason: '1 katori has 3.6 mg of iron.', highlights: [], alternatives: [] }] }] }

let server
let calls
beforeEach(() => {
  vi.stubGlobal('scrollTo', () => {});
  ({ server, calls } = fakeServer({ 'GET /auth/session': { user: asha }, 'GET /reports': [], 'GET /reports/progress': { series: [], unchecked: 0, undated: 0 }, 'GET /reports/tests': tests, 'GET /reports/r1': report, 'GET /reports/r1/foods': ironFoods }))
})
const called = (key) => calls.filter((c) => c.key === key)

test('a report is uploaded, checked, explained and deleted', async () => {
  server['POST /reports/upload'] = [201, report]
  server['PUT /reports/r1'] = checked
  server['DELETE /reports/r1'] = [204, null]
  open('/reports')
  expect(await screen.findByText(/No reports yet/, {}, slow)).toBeInTheDocument()
  await userEvent.upload(screen.getByLabelText(/Choose a lab report/), pdf)
  expect(await screen.findByRole('heading', { level: 1, name: 'Check the numbers' }, slow)).toBeInTheDocument()
  expect(called('POST /reports/upload')[0].sent).toBe(pdf)
  expect(screen.queryByText('Below range')).toBeNull()

  expect(screen.getByText('That is 12 March 2026')).toBeInTheDocument()
  // The unreadable value has to be filled in by the person.
  const save = screen.getByRole('button', { name: 'Save and show my foods' })
  await userEvent.click(save)
  const row = screen.getByRole('group', { name: 'Vitamin D (25-OH)' })
  expect(within(row).getByText('Enter the number from your report')).toBeInTheDocument()
  expect(called('PUT /reports/r1')).toHaveLength(0)
  await userEvent.type(within(row).getByLabelText('Result'), '11.2')
  await userEvent.selectOptions(screen.getByLabelText('Add a result we missed'), 'zinc')
  await userEvent.type(within(screen.getByRole('group', { name: 'Zinc' })).getByLabelText('Result'), '80')
  await userEvent.click(save)

  expect(await screen.findByText('Below range')).toBeInTheDocument()
  expect(called('PUT /reports/r1')[0].sent).toEqual({ collected_on: '2026-03-12', results: [
    { test: 'iron', value: 45, unit: 'µg/dL', ref_low: 50, ref_high: 170 },
    { test: 'vitamin_d', value: 11.2, unit: 'ng/mL', ref_low: null, ref_high: null },
    { test: 'zinc', value: 80, unit: null, ref_low: null, ref_high: null },
  ] })
  expect(await screen.findByRole('link', { name: 'See more foods with iron' })).toHaveAttribute('href', '/foods?nutrient=iron&suits_me=true')
  expect(screen.getByText('This is education, not a diagnosis.')).toBeInTheDocument()

  await userEvent.click(screen.getByRole('button', { name: 'Delete report' }))
  expect(called('DELETE /reports/r1')).toHaveLength(0)
  await userEvent.click(screen.getByRole('button', { name: 'Yes, delete it' }))
  expect(await screen.findByRole('heading', { name: 'Your reports' }, slow)).toBeInTheDocument()
})

test('a suggested food can be added to the meal plan', async () => {
  server['GET /reports/r1'] = checked
  let hasPlan = false
  server['POST /meals/items'] = () => (hasPlan ? [201, {}] : failure(404, 'You have no meal plan for that week yet.'))
  open('/reports/r1')
  const eat = within(await screen.findByRole('region', { name: 'What to eat after this report' }, slow))
  expect(await eat.findByText('Because Iron is below the printed range.')).toBeInTheDocument()
  await userEvent.click(eat.getByRole('button', { name: 'Add to meal plan: Spinach, cooked' }))
  await userEvent.selectOptions(eat.getByLabelText('Day'), addDays(today(), 2))
  await userEvent.selectOptions(eat.getByLabelText('Meal'), 'dinner')
  await userEvent.click(eat.getByRole('button', { name: 'Add one portion' }))
  expect(await eat.findByRole('alert')).toHaveTextContent('no meal plan')
  expect(eat.getByRole('link', { name: 'Open the planner' })).toHaveAttribute('href', '/planner')
  hasPlan = true
  await userEvent.click(eat.getByRole('button', { name: 'Add one portion' }))
  expect(await eat.findByText(/Added to dinner on/)).toBeInTheDocument()
  const { sent } = called('POST /meals/items')[1]
  expect(sent).toMatchObject({ slot: 'dinner', food_id: 7 })
  expect(addDays(sent.week_start, sent.day)).toBe(addDays(today(), 2))
})

test('a week of meals is planned from the report, after asking', async () => {
  const day = (i) => ({ day: i, date: addDays(weekStart(), i), meals: [], totals: [] })
  const plan = { id: 'p1', week_start: weekStart(), report: { id: 'r1', created_at: report.created_at, collected_on: '2026-03-12', aims: ['more iron'] }, days: [0, 1, 2, 3, 4, 5, 6].map(day), foods: [], grocery: [], notes: [] }
  server['GET /reports/r1'] = checked
  server['GET /reports/r1/foods'] = { ...ironFoods, can_plan: true }
  server['GET /profile/me'] = { diet: 'vegan' }
  server[planKey] = { plan }
  server['POST /meals/generate'] = plan
  open('/reports/r1')
  await userEvent.click(await screen.findByRole('button', { name: 'Make my meal plan from this report' }, slow))
  const replace = await screen.findByRole('button', { name: 'Yes, replace them' })
  expect(called('POST /meals/generate')).toHaveLength(0)
  await userEvent.click(replace)
  expect(await screen.findByRole('link', { name: 'your report (12 March 2026)' }, slow)).toHaveAttribute('href', '/reports/r1')
  expect(screen.getByText(/for more iron/)).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'Make a new plan' }))
  await userEvent.click(screen.getByRole('button', { name: 'Yes, and keep following my report' }))
  await userEvent.click(await screen.findByRole('button', { name: 'Make a new plan' }))
  await userEvent.click(screen.getByRole('button', { name: 'Yes, without the report' }))
  const week = { week_start: weekStart() }
  await waitFor(() => expect(called('POST /meals/generate').map((c) => c.sent)).toEqual([{ ...week, report_id: 'r1' }, { ...week, report_id: 'r1' }, week]))
})

test('food ideas say when they are held back, missing or need a diet', async () => {
  server['GET /reports/r1'] = checked
  server['GET /reports/r1/foods'] = { ...ironFoods, needs_diet: true, held: ['Potassium is above.'], no_ideas: ['Sodium'], no_range: ['HbA1c'], groups: [{ ...ironFoods.groups[0], items: [] }] }
  open('/reports/r1')
  expect(await screen.findByText('Potassium is above.', {}, slow)).toBeInTheDocument()
  expect(screen.getByRole('link', { name: 'Complete profile' })).toBeInTheDocument()
  expect(screen.getByText(/Ask your doctor about Sodium/)).toBeInTheDocument()
  expect(screen.getByText(/No range was found for HbA1c/)).toBeInTheDocument()
})

test('wrong files are refused and server messages are shown', async () => {
  server['POST /reports/upload'] = failure(422, 'This PDF has a password.')
  open('/reports')
  const input = await screen.findByLabelText(/Choose a lab report/, {}, slow)
  await userEvent.setup({ applyAccept: false }).upload(input, new File(['hi'], 'notes.txt', { type: 'text/plain' }))
  expect(screen.getByRole('alert')).toHaveTextContent('Upload a PDF, JPG or PNG file.')
  expect(called('POST /reports/upload')).toHaveLength(0)
  await userEvent.upload(input, pdf)
  await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('This PDF has a password.'))
})

test('a range must run from low to high', async () => {
  server['GET /reports/r1'] = { ...report, results: [iron] }
  open('/reports/r1')
  const end = await screen.findByLabelText('Range ends at', {}, slow)
  await userEvent.clear(end)
  await userEvent.type(end, '40')
  await userEvent.click(screen.getByRole('button', { name: 'Save and show my foods' }))
  expect(screen.getByText('This must be higher than the start')).toBeInTheDocument()
  expect(called('PUT /reports/r1')).toHaveLength(0)
})

test('the list shows what still needs checking', async () => {
  server['GET /reports'] = [{ ...report, result_count: 2, outside_count: null }, { ...report, id: 'r2', checked: true, result_count: 1, outside_count: 1 }]
  open('/reports')
  expect(await screen.findByText('2 results, waiting for you to check', {}, slow)).toBeInTheDocument()
  expect(screen.getByText('1 result, 1 outside the printed range')).toBeInTheDocument()
})

const point = (report_id, date, value, more) => ({ report_id, date, value, ref_low: 50, ref_high: 170, status: 'within', ...more })
const listed = { ...report, checked: true, result_count: 1, outside_count: 0 }

test('progress shows each result and how the latest one changed', async () => {
  server['GET /reports'] = [listed]
  server['GET /reports/progress'] = { unchecked: 1, undated: 0, series: [
    { test: 'iron', label: 'Iron', unit: 'µg/dL', points: [point('r1', '2026-03-12', 45, { status: 'below' }), point('r2', '2026-06-29', 62.5)] },
    { test: 'hba1c', label: 'HbA1c', unit: '%', points: [point('r1', '2026-03-12', 5.6, { ref_low: null, ref_high: 5.6 }), point('r2', '2026-06-29', 5.3, { ref_low: null, ref_high: null, status: 'no_range' })] },
  ] }
  open('/reports')
  const iron = await screen.findByRole('region', { name: 'Iron over time' }, slow)
  expect(iron).toHaveTextContent('Latest: 62.5 µg/dL on 29 June 2026. That is 17.5 µg/dL higher than on 12 March 2026.')
  expect(iron).toHaveTextContent('Shaded area: the range printed on your reports, 50 to 170')
  expect(within(iron).getByRole('row', { name: /12 March 2026 45 µg\/dL 50 to 170 Below range/ })).toBeInTheDocument()
  expect(within(iron).getByRole('link', { name: '29 June 2026' })).toHaveAttribute('href', '/reports/r2')
  expect(screen.getByText(/1 report is waiting for you to check/)).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'HbA1c' }))
  const sugar = screen.getByRole('region', { name: 'HbA1c over time' })
  expect(sugar).toHaveTextContent('That is 0.3 points lower than')
  expect(sugar).toHaveTextContent('not the same on every report')
})

test('progress explains what is needed for a chart', async () => {
  server['GET /reports'] = [listed]
  open('/reports')
  expect(await screen.findByText(/on two of your checked reports with different dates/, {}, slow)).toBeInTheDocument()
})

test('the shaded area is on the right side of a range with one end', () => {
  const values = (...all) => all.map((value) => ({ value }))
  const upTo = chartScale(values(5.9, 5.6, 5.3), { ref_low: null, ref_high: 5.6 })
  expect(upTo.shade).toEqual([5.2, 5.6])
  expect(upTo.ticks).toEqual([5.2, 5.4, 5.6, 5.8, 6])
  expect(chartScale(values(45, 52), { ref_low: 40, ref_high: null }).shade).toEqual([40, 55])
  expect(chartScale(values(14.6, 38.5), { ref_low: 30, ref_high: 100 }).shade).toEqual([30, 100])
  // Room is kept on the shaded side even when every result is outside it.
  const outside = chartScale(values(8, 7), { ref_low: null, ref_high: 6 })
  expect(outside.shade[0]).toBeLessThan(outside.shade[1])
  expect(chartScale(values(5, 5), null)).toMatchObject({ shade: null })
  expect(chartScale(values(0, 0), null).domain[0]).toBe(0)
})

test('changes and ranges are described exactly', () => {
  const points = [point('a', '2026-01-01', 1.1), point('b', '2026-02-01', 1.1)]
  expect(describeChange({ points, unit: null }, (d) => d)).toBe('Latest: 1.1 on 2026-02-01. That is the same as on 2026-01-01.')
  expect(sharedRange(points)).toEqual({ ref_low: 50, ref_high: 170 })
  expect(sharedRange([points[0], { ...points[1], ref_high: 160 }])).toBeNull()
})
