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

/** The printed range when every point has the same one, otherwise null. */
export function sharedRange(points) {
  const [{ ref_low, ref_high }] = points
  if (ref_low === null && ref_high === null) return null
  return points.every((p) => p.ref_low === ref_low && p.ref_high === ref_high) ? { ref_low, ref_high } : null
}

/** Round axis steps that fit the values and the range, plus the exact part of the axis to shade. An open-ended range is shaded to the edge. */
export function chartScale(points, range) {
  const all = [...points.map((p) => p.value), range?.ref_low, range?.ref_high].filter((v) => v != null)
  const [min, max] = [Math.min(...all), Math.max(...all)]
  const rough = (max - min || Math.abs(max) || 1) / 4
  const power = 10 ** Math.floor(Math.log10(rough))
  const step = [1, 2, 5, 10].find((n) => n * power >= rough * 0.999) * power
  let first = Math.floor(min / step)
  let last = Math.ceil(max / step)
  // Leave room to see the shaded side of a range that has only one end.
  if (range && range.ref_low === null && first * step >= range.ref_high) first -= 1
  if (range && range.ref_high === null && last * step <= range.ref_low) last += 1
  if (first === last) { first -= 1; last += 1 }
  first = Math.max(first, 0)
  const ticks = Array.from({ length: last - first + 1 }, (_, i) => Number(((first + i) * step).toPrecision(10)))
  return { ticks, domain: [ticks[0], ticks.at(-1)], shade: range && [range.ref_low ?? ticks[0], range.ref_high ?? ticks.at(-1)] }
}

/** Says how the latest result differs from the one before, without calling it good or bad. */
export function describeChange({ points, unit }, showDate) {
  const last = points.at(-1)
  const before = points.at(-2)
  const amount = (n) => (unit ? `${n} ${unit}` : String(n))
  const change = Number((last.value - before.value).toFixed(3))
  // "0.2 % lower" could be read as a share of the old result, so percentages change by points.
  const by = unit === '%' ? `${Math.abs(change)} points` : amount(Math.abs(change))
  const start = `Latest: ${amount(last.value)} on ${showDate(last.date)}.`
  return change === 0 ? `${start} That is the same as on ${showDate(before.date)}.` : `${start} That is ${by} ${change > 0 ? 'higher' : 'lower'} than on ${showDate(before.date)}.`
}

const longDate = { day: 'numeric', month: 'long', year: 'numeric' }
export const reportDate = ({ collected_on: day, created_at: added }) => (day ? new Date(`${day}T00:00`).toLocaleDateString('en-IN', longDate) : `Added ${new Date(added).toLocaleDateString('en-IN', longDate)}`)
export const countResults = (n) => (n === 1 ? '1 result' : `${n} results`)
