import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'
import { asha, failure, fakeServer, open, slow } from './helpers'

const blank = { status: null, summary: null, about: null, food_nutrient: null }
const iron = { test: 'iron', label: 'Iron', value: 45, unit: 'µg/dL', ref_low: 50, ref_high: 170, source_line: 'Iron 45 ug/dl 50-170', unclear: false, ...blank }
const vitaminD = { test: 'vitamin_d', label: 'Vitamin D (25-OH)', value: null, unit: 'ng/mL', ref_low: null, ref_high: null, source_line: 'Vitamin D 1l.2 ng/mL', unclear: true, ...blank }
const report = { id: 'r1', created_at: '2026-12-28T10:00:00Z', collected_on: '2026-03-12', checked: false, read_by: 'ocr', results: [iron, vitaminD], notes: [] }
const checked = { ...report, checked: true, notes: ['This is education, not a diagnosis.'], results: [{ ...iron, status: 'below', summary: 'Below the range printed on your report.', about: 'About iron.', food_nutrient: 'iron' }] }
const tests = [{ id: 'iron', label: 'Iron', units: ['µg/dL', 'µmol/L'] }, { id: 'vitamin_d', label: 'Vitamin D (25-OH)', units: ['ng/mL', 'nmol/L'] }, { id: 'zinc', label: 'Zinc', units: ['µg/dL'] }]
const pdf = new File(['%PDF-'], 'my report.pdf', { type: 'application/pdf' })

let server
let calls
beforeEach(() => {
  vi.stubGlobal('scrollTo', () => {});
  ({ server, calls } = fakeServer({ 'GET /auth/session': { user: asha }, 'GET /reports': [], 'GET /reports/tests': tests, 'GET /reports/r1': report }))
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
  const save = screen.getByRole('button', { name: 'The numbers match my report' })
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
  expect(screen.getByRole('link', { name: 'See foods with iron' })).toHaveAttribute('href', '/foods?nutrient=iron&suits_me=true')
  expect(screen.getByText('This is education, not a diagnosis.')).toBeInTheDocument()

  await userEvent.click(screen.getByRole('button', { name: 'Delete report' }))
  expect(called('DELETE /reports/r1')).toHaveLength(0)
  await userEvent.click(screen.getByRole('button', { name: 'Yes, delete it' }))
  expect(await screen.findByRole('heading', { name: 'Your reports' }, slow)).toBeInTheDocument()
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
  await userEvent.click(screen.getByRole('button', { name: 'The numbers match my report' }))
  expect(screen.getByText('This must be higher than the start')).toBeInTheDocument()
  expect(called('PUT /reports/r1')).toHaveLength(0)
})

test('the list shows what still needs checking', async () => {
  server['GET /reports'] = [{ ...report, result_count: 2, outside_count: null }, { ...report, id: 'r2', checked: true, result_count: 1, outside_count: 1 }]
  open('/reports')
  expect(await screen.findByText('2 results, waiting for you to check', {}, slow)).toBeInTheDocument()
  expect(screen.getByText('1 result, 1 outside the printed range')).toBeInTheDocument()
})
