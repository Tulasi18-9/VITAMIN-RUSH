import { useState } from 'react'
import { Link } from 'react-router-dom'
import useRequest from '../../hooks/useRequest'
import { getSwaps } from '../../services/foods'
import { formatAmount } from '../../utils/foods'
import LoadError from '../common/LoadError'
import FoodImage from './FoodImage'

const selectClass = 'min-h-12 rounded-full bg-cream px-5 text-base text-forest'

function Bar({ label, value, max, unit, colour }) {
  return (
    <div className="mt-1.5 grid grid-cols-[1fr_auto] items-center gap-3 text-sm">
      <div className="h-2.5 rounded-full bg-forest/15"><div className={`h-full rounded-full ${colour}`} style={{ width: `${max ? (value / max) * 100 : 0}%` }} /></div>
      <span><span className="sr-only">{label}: </span>{formatAmount(value, unit)}</span>
    </div>
  )
}

export default function SwapList({ foodId, meta }) {
  const [focus, setFocus] = useState('')
  const [cheaper, setCheaper] = useState(false)
  const { data, error, loading, retry } = useRequest(`${foodId}|${focus}|${cheaper}`, (signal) => getSwaps(foodId, { focus, cheaper }, signal))
  const nutrient = (id) => meta.nutrients.find((n) => n.id === id)
  const lower = (id) => nutrient(id).label.replace(/^./, (c) => c.toLowerCase())
  return (
    <div>
      <div className="flex flex-wrap items-center gap-3">
        <label className="flex flex-wrap items-center gap-3">Match on
          <select value={focus} onChange={(e) => setFocus(e.target.value)} className={selectClass}>
            <option value="">its main nutrients</option>
            {meta.nutrients.filter((n) => n.daily_value && !['sodium', 'saturated_fat', 'fat', 'carbs'].includes(n.id)).map((n) => <option key={n.id} value={n.id}>{n.label}</option>)}
          </select>
        </label>
        <label className="flex min-h-12 cursor-pointer items-center gap-3 rounded-full border border-cream/40 px-5 has-focus-visible:outline-3"><input type="checkbox" checked={cheaper} onChange={(e) => setCheaper(e.target.checked)} className="size-5 accent-turmeric" />Only lower cost</label>
      </div>
      {error && <div className="mt-5"><LoadError message={error.message} onRetry={retry} /></div>}
      {!data && loading && <p role="status" className="mt-6">Finding swaps</p>}
      {data && (
        <div aria-busy={loading} className={loading ? 'opacity-60' : ''}>
          <p role="status" className="mt-5">{data.swaps.length
            ? `Matched on ${data.focus.map(lower).join(', ')}. Each bar pair shows ${data.food.name} first, then the swap, per typical portion.`
            : data.focus.length ? 'No close match suits you with these choices. Try another nutrient or allow any cost.' : `${data.food.name} is not a strong source of any one nutrient, so pick a nutrient to match.`}</p>
          <ul className="mt-5 grid gap-4 md:grid-cols-2">
            {data.swaps.map(({ food, matches, costs_less }) => (
              <li key={food.id} className="rounded-card bg-cream p-6 text-forest">
                <div className="flex items-center gap-4">
                  <FoodImage food={food} className="size-14 border border-forest/20" />
                  <div className="min-w-0"><h3 className="text-xl"><Link to={`/foods/${food.id}`} className="underline-offset-4 hover:underline">{food.name}</Link></h3><p className="text-sm">{food.serving_label}{costs_less && ', usually costs less'}</p></div>
                </div>
                {matches.map((m) => {
                  const max = Math.max(m.original, m.swap)
                  const { label, unit } = nutrient(m.nutrient)
                  return <div key={m.nutrient} className="mt-4"><p className="font-medium">{label}</p><Bar label={data.food.name} value={m.original} max={max} unit={unit} colour="bg-turmeric" /><Bar label={food.name} value={m.swap} max={max} unit={unit} colour="bg-curry" /></div>
                })}
              </li>
            ))}
          </ul>
          <ul className="mt-6 space-y-1 text-sm text-cream/80">{data.notes.map((n) => <li key={n}>{n}</li>)}</ul>
        </div>
      )}
    </div>
  )
}
