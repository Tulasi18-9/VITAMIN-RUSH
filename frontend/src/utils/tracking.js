import { formatAmount } from './foods'

export const slots = { breakfast: 'Breakfast', lunch: 'Lunch', snack: 'Evening snack', dinner: 'Dinner' }
export const habits = { ate_fruit: 'Ate fruit', ate_vegetables: 'Ate vegetables', moved_30_minutes: 'Moved for 30 minutes', slept_7_hours: 'Slept 7 hours or more', no_sugary_drinks: 'No sugary drinks' }
export const streakNames = { food: 'Logged food', water: 'Reached your water goal', ...habits }

/** The meal people most likely mean at this hour. */
export const slotNow = (hour = new Date().getHours()) => (hour < 11 ? 'breakfast' : hour < 16 ? 'lunch' : hour < 19 ? 'snack' : 'dinner')
export const formatWater = (ml) => (ml < 1000 ? `${Math.round(ml)} ml` : `${Number((ml / 1000).toFixed(2))} litres`)
export const countDays = (n) => `${n} ${n === 1 ? 'day' : 'days'}`

/** A day's amount in words. Says so when some foods have no value, and marks doubtful ones. */
export function formatTotal(total, unit) {
  if (!total) return 'Nothing logged'
  if (total.amount === null) return 'Not available'
  return `${total.partial ? 'at least ' : ''}${formatAmount(total.amount, unit)}${total.high ? ' *' : ''}`
}
export const totalNotes = (totals) => [
  totals.some((t) => t.partial) && '"At least" means some foods have no value in our sources.',
  totals.some((t) => t.high) && '* Includes a value that is probably too high for food made in India.',
].filter(Boolean).join(' ')
