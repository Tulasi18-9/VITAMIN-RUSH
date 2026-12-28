import { X } from 'lucide-react'
import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import LoadError from '../components/common/LoadError'
import Loader from '../components/common/Loader'
import FoodImage from '../components/food/FoodImage'
import FoodSearch from '../components/food/FoodSearch'
import { MAX_COMPARE } from '../context/CompareContext'
import useRequest from '../hooks/useRequest'
import { compareFoods, getFood, getFoodMeta } from '../services/foods'
import { formatAmount, inPortion } from '../utils/foods'

export default function ComparePage() {
  const [params, setParams] = useSearchParams()
  const [per100, setPer100] = useState(false)
  const ids = [...new Set(params.getAll('ids'))].slice(0, MAX_COMPARE)
  const meta = useRequest('meta', getFoodMeta)
  const { data, error, loading, retry } = useRequest(ids.join(','), async (signal) => (ids.length > 1 ? compareFoods(ids, signal) : Promise.all(ids.map((id) => getFood(id, signal)))))
  const setIds = (next) => setParams(next.map((id) => ['ids', String(id)]))
  const foods = data ?? []
  const grams = (food) => (per100 ? 100 : food.serving_grams)

  return (
    <div className="mx-auto max-w-6xl">
      <title>Compare foods | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">Compare foods</h1>
      {ids.length < MAX_COMPARE && <div className="mt-7"><FoodSearch label={ids.length ? 'Add another food' : 'Choose the first food'} onPick={(f) => !ids.includes(String(f.id)) && setIds([...ids, f.id])} /></div>}
      {error || meta.error
        ? <div className="mt-8"><LoadError message={(error ?? meta.error).message} onRetry={() => { retry(); meta.retry() }} /></div>
        : !meta.data || (loading && !data) ? <Loader label="Loading comparison" /> : foods.length === 0 ? <p className="mt-8 text-lg text-cream/80">Pick two to four foods to see them side by side.</p> : (
          <>
            <div role="group" aria-label="Amount" className="mt-7 flex gap-2">
              {[[false, 'Typical portions'], [true, 'Per 100 g']].map(([value, label]) => <button key={label} type="button" aria-pressed={per100 === value} onClick={() => setPer100(value)} className="min-h-11 rounded-full border border-cream/35 px-5 font-medium hover:bg-cream/10 aria-pressed:border-turmeric aria-pressed:bg-turmeric aria-pressed:text-forest">{label}</button>)}
            </div>
            <div aria-busy={loading} className="glass mt-5 overflow-x-auto rounded-card" tabIndex={0} role="region" aria-label="Comparison table">
              <table className="w-full min-w-max border-collapse text-left">
                <thead>
                  <tr>
                    <th scope="col" className="sticky left-0 z-10 bg-forest p-4 font-medium">Nutrient</th>
                    {foods.map((food) => (
                      <th key={food.id} scope="col" className="w-48 p-4 align-top font-normal">
                        <div className="flex items-start justify-between"><FoodImage food={food} className="size-14" /><button type="button" aria-label={`Remove ${food.name}`} onClick={() => setIds(ids.filter((id) => id !== String(food.id)))} className="grid size-11 place-items-center rounded-full hover:bg-cream/15"><X aria-hidden="true" className="size-5" /></button></div>
                        <Link to={`/foods/${food.id}`} className="mt-3 block w-40 font-display text-lg font-semibold underline-offset-4 hover:underline">{food.name}</Link>
                        <span className="text-sm text-cream/75">{per100 || food.serving_label === '100 g' ? '100 g' : `${food.serving_label} (${food.serving_grams} g)`}</span>
                        {food.conflict && <span className="mt-1 block w-40 text-sm text-saffron">{food.conflict}</span>}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {meta.data.nutrients.map((n) => {
                    const amounts = foods.map((food) => inPortion(food, n.id, grams(food)))
                    const top = Math.max(...amounts.map((a) => a ?? 0))
                    return (
                      <tr key={n.id} className="border-t border-cream/15">
                        <th scope="row" className="sticky left-0 z-10 max-w-40 bg-forest p-4 font-medium">{n.label}</th>
                        {foods.map((food, i) => (
                          <td key={food.id} className="p-4">
                            <span className={amounts[i] === null ? 'text-cream/75 italic' : 'font-semibold'}>{formatAmount(amounts[i], n.unit)}{food.fortified.includes(n.id) && ' *'}</span>
                            {amounts[i] !== null && <div aria-hidden="true" className="mt-2 h-1.5 w-36 rounded-full bg-cream/15"><div className="h-full rounded-full bg-turmeric" style={{ width: `${top ? (amounts[i] / top) * 100 : 0}%` }} /></div>}
                          </td>
                        ))}
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
            <p className="mt-4 text-sm text-cream/80">"Not available" means the source has no value. It does not mean zero.{foods.some((f) => f.fortified.length) && ' * Probably too high for food made in India. The food\'s own page explains why.'}</p>
          </>
        )}
    </div>
  )
}
