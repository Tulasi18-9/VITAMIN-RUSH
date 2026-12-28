export const statuses = {
  below: ['Below range', 'bg-saffron text-forest'],
  within: ['Within range', 'bg-leaf text-forest'],
  above: ['Above range', 'bg-turmeric text-forest'],
  no_range: ['No range printed', 'border border-cream/40'],
}

export function formatRange({ ref_low: low, ref_high: high, unit }) {
  if (low === null && high === null) return 'Not found'
  const text = low === null ? `Up to ${high}` : high === null ? `${low} or more` : `${low} to ${high}`
  return unit ? `${text} ${unit}` : text
}

const longDate = { day: 'numeric', month: 'long', year: 'numeric' }
export const reportDate = ({ collected_on: day, created_at: added }) => (day ? new Date(`${day}T00:00`).toLocaleDateString('en-IN', longDate) : `Added ${new Date(added).toLocaleDateString('en-IN', longDate)}`)
export const countResults = (n) => (n === 1 ? '1 result' : `${n} results`)
