const pad = (n) => String(n).padStart(2, '0')
const toIso = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`

/** Monday of this week on the person's own calendar, moved by whole weeks. */
export function weekStart(offset = 0, now = new Date()) {
  const day = new Date(now.getFullYear(), now.getMonth(), now.getDate())
  day.setDate(day.getDate() - ((day.getDay() + 6) % 7) + offset * 7)
  return toIso(day)
}
export const todayIndex = (now = new Date()) => (now.getDay() + 6) % 7
export const formatDay = (iso, options) => new Date(`${iso}T00:00`).toLocaleDateString('en-IN', options)
export const today = (now = new Date()) => toIso(now)
export function addDays(iso, days) {
  const day = new Date(`${iso}T00:00`)
  day.setDate(day.getDate() + days)
  return toIso(day)
}
export const mondayOf = (iso) => weekStart(0, new Date(`${iso}T00:00`))
