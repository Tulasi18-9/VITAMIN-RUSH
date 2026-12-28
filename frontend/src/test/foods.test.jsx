import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test } from 'vitest'
import { asha, failure, fakeServer, open, slow } from './helpers'

const meta = {
  nutrients: [['energy', 'Calories', 'kcal', null, 'main'], ['protein', 'Protein', 'g', 50, 'main'], ['iron', 'Iron', 'mg', 18, 'mineral'], ['vitamin_d', 'Vitamin D', 'µg', 20, 'vitamin']].map(([id, label, unit, daily_value, group]) => ({ id, label, unit, daily_value, group })),
  categories: [], daily_value_note: 'A general guide.',
}
const food = (id, name, more = {}) => ({
  id, name, aliases: [], category: 'legumes', diet: 'vegan', cost_level: 1, serving_grams: 200, serving_label: '1 bowl', image_url: null, source_name: 'USDA', fortified: [], conflict: null,
  per_100g: { energy: 100, protein: 8, iron: 2, vitamin_d: null }, description: name, source_url: 'https://fdc.nal.usda.gov/', source_note: '', allergens: [], allergen_note: '', ...more,
})
const dal = food(1, 'Dal', { conflict: 'Contains or may contain milk, which you avoid', fortified: ['iron'] })
const rajma = food(2, 'Rajma')
const page = (items, more) => ({ items, total: items.length, page: 1, page_size: 24, corrected_to: null, ...more })

let server
let calls
beforeEach(() => {
  ({ server, calls } = fakeServer({ 'GET /auth/session': { user: asha }, 'GET /foods/meta': meta, 'GET /foods?page=1': page([dal, rajma]), 'GET /foods/1': dal, 'GET /foods/2': rajma, 'GET /foods/1/swaps': { food: dal, focus: ['protein'], swaps: [{ food: rajma, matches: [{ nutrient: 'protein', original: 16, swap: 12 }], costs_less: true }], notes: ['Not medical advice.'] } }))
})

test('foods can be filtered, and warnings are shown', async () => {
  server['GET /foods?nutrient=iron&page=1'] = page([rajma])
  open('/foods')
  expect(await screen.findByText('Contains or may contain milk, which you avoid', {}, slow)).toBeInTheDocument()
  await userEvent.selectOptions(screen.getByLabelText('Highest in'), 'iron')
  expect(await screen.findByText('1 food')).toBeInTheDocument()
  expect(screen.getByText('Iron per 100 g')).toBeInTheDocument()
})

test('suggestions work with the keyboard', async () => {
  server['GET /foods/suggestions?q=ra'] = [{ id: 2, name: 'Rajma', matched: 'Rajma' }]
  open('/foods')
  await userEvent.type(await screen.findByRole('combobox', { name: /Search in English/ }, slow), 'ra')
  await screen.findByRole('option', { name: 'Rajma' })
  await userEvent.keyboard('{ArrowDown}{Enter}')
  expect(await screen.findByRole('heading', { level: 1, name: 'Rajma' }, slow)).toBeInTheDocument()
})

test('an empty search offers a way back', async () => {
  server['GET /foods?q=zzz&page=1'] = page([])
  open('/foods?q=zzz')
  await userEvent.click(await screen.findByRole('button', { name: 'Clear all filters' }, slow))
  expect(await screen.findByText('2 foods')).toBeInTheDocument()
})

test('food details scale with the portion and never show missing as zero', async () => {
  open('/foods/1')
  const minerals = await screen.findByRole('region', { name: 'Minerals' }, slow)
  expect(minerals).toHaveTextContent('4 mg (22%)')
  expect(screen.getByRole('region', { name: 'Vitamins' })).toHaveTextContent('Not available')
  expect(screen.getByText(/Probably too high for food made in India/)).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: '100 g' }))
  expect(minerals).toHaveTextContent('2 mg (11%)')
  expect(await screen.findByText('1 bowl, usually costs less')).toBeInTheDocument()
})

test('picking two foods leads to a comparison', async () => {
  server['GET /foods/compare?ids=1&ids=2'] = [dal, rajma]
  open('/foods')
  await userEvent.click(await screen.findByRole('button', { name: 'Compare Dal' }, slow))
  await userEvent.click(screen.getByRole('button', { name: 'Compare Rajma' }))
  await userEvent.click(screen.getByRole('link', { name: 'Compare 2' }))
  const table = await screen.findByRole('table', {}, slow)
  expect(within(table).getAllByText('16 g')).toHaveLength(2)
  await userEvent.click(screen.getByRole('button', { name: 'Per 100 g' }))
  expect(within(table).getAllByText('8 g')).toHaveLength(2)
})

test('barcodes are checked before asking the server', async () => {
  server['GET /foods/barcode/8901058851298'] = failure(502, 'Open Food Facts is not answering right now.')
  open('/foods')
  const input = await screen.findByLabelText('Barcode number', {}, slow)
  await userEvent.type(input, '12{Enter}')
  expect(await screen.findByText(/8 to 14 digits/)).toBeInTheDocument()
  expect(calls.some((c) => c.key.includes('barcode'))).toBe(false)
  await userEvent.clear(input)
  await userEvent.type(input, '8901058851298{Enter}')
  expect(await screen.findByText(/not answering/)).toBeInTheDocument()
})

test('For you asks for a diet first, then explains each food', async () => {
  server['GET /recommendations'] = { needs_diet: true, groups: [], notes: [] }
  const { unmount } = open('/for-you')
  expect(await screen.findByRole('heading', { name: 'First, tell us your diet' }, slow)).toBeInTheDocument()
  unmount()
  server['GET /recommendations'] = { needs_diet: false, notes: ['Cost note'], groups: [{ goal: 'more_protein', title: 'More protein', tip: 'Tip', items: [{ food: rajma, reason: '1 bowl has 16 g of protein.', highlights: [{ nutrient: 'protein', amount: 16, percent_daily_value: 32 }], alternatives: [{ id: 1, name: 'Dal', matched: 'Dal' }] }] }] }
  open('/for-you')
  expect(await screen.findByText('1 bowl has 16 g of protein.', {}, slow)).toBeInTheDocument()
  expect(screen.getByText('Protein 16 g')).toBeInTheDocument()
  expect(screen.getByRole('link', { name: 'Dal' })).toBeInTheDocument()
})

test('the swap engine starts from a chosen food', async () => {
  server['GET /foods/suggestions?q=dal'] = [{ id: 1, name: 'Dal', matched: 'Dal' }]
  open('/swap')
  await userEvent.type(await screen.findByRole('combobox', { name: 'What do you want to swap?' }, slow), 'dal')
  await userEvent.click(await screen.findByRole('option', { name: 'Dal' }))
  expect(await screen.findByRole('heading', { name: 'Instead of Dal' }, slow)).toBeInTheDocument()
  expect(await screen.findByRole('link', { name: 'Rajma' })).toBeInTheDocument()
})
