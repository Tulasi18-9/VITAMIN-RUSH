import { Link } from 'react-router-dom'
import { formatRange, statuses } from '../../utils/reports'

/** Marks the value on a line whose middle half is the printed range. Only drawn when both ends were printed. */
function RangeBar({ value, low, high }) {
  const place = Math.min(98, Math.max(2, 25 + ((value - low) / (high - low)) * 50))
  return (
    <div aria-hidden="true" className="relative mt-5 h-3 rounded-full bg-cream/15">
      <div className="absolute inset-y-0 left-1/4 w-1/2 rounded-full bg-leaf" />
      <div className="absolute -inset-y-1.5 w-1.5 -translate-x-1/2 rounded-full bg-cream ring-3 ring-forest" style={{ left: `${place}%` }} />
    </div>
  )
}

export default function ResultCard({ result }) {
  const [status, colour] = statuses[result.status]
  return (
    <li className="glass flex flex-col rounded-card p-6">
      <div className="flex flex-wrap items-start justify-between gap-3"><h2 className="text-xl">{result.label}</h2><span className={`rounded-full px-3 py-1 text-sm font-semibold ${colour}`}>{status}</span></div>
      <p className="mt-3 font-display text-3xl font-semibold">{result.value}{result.unit && <span className="text-lg"> {result.unit}</span>}</p>
      <p className="mt-1 text-sm text-cream/80">Range on your report: {formatRange(result)}</p>
      {result.ref_low !== null && result.ref_high !== null && <RangeBar value={result.value} low={result.ref_low} high={result.ref_high} />}
      <p className="mt-5">{result.summary}</p>
      <p className="mt-3 text-cream/80">{result.about}</p>
      {result.food_nutrient && <p className="mt-auto pt-5"><Link to={`/foods?nutrient=${result.food_nutrient}&suits_me=true`} className="font-semibold underline underline-offset-4">See foods with {result.food_nutrient.replace('_', ' ').replace(/ [bd]/, (s) => s.toUpperCase())}</Link></p>}
    </li>
  )
}
