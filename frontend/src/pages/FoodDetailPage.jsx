import { ArrowLeft, ExternalLink } from 'lucide-react'
import { useEffect, useId, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import Button from '../components/common/Button'
import LoadError from '../components/common/LoadError'
import Loader from '../components/common/Loader'
import { Conflict } from '../components/food/FoodCard'
import FoodImage from '../components/food/FoodImage'
import NutrientTable from '../components/food/NutrientTable'
import SwapList from '../components/food/SwapList'
import { MAX_COMPARE, useCompare } from '../context/CompareContext'
import useRequest from '../hooks/useRequest'
import { getFood, getFoodMeta } from '../services/foods'
import { categories, costNames, dietNames } from '../utils/foods'

function Portion({ food, grams, setGrams }) {
  const id = useId()
  const [text, setText] = useState(String(grams))
  const change = (value) => { setText(value); const n = Number(value); if (n > 0 && n <= 2000) setGrams(n) }
  const valid = Number(text) > 0 && Number(text) <= 2000
  return (
    <div className="flex flex-wrap items-end gap-3">
      <div><label htmlFor={id} className="mb-1.5 block font-semibold">Portion in grams</label><input id={id} type="number" min="1" max="2000" value={text} aria-invalid={!valid} onChange={(e) => change(e.target.value)} className="min-h-12 w-32 rounded-2xl bg-cream px-4 text-base text-forest" /></div>
      <button type="button" onClick={() => change(String(food.serving_grams))} className="min-h-12 rounded-full border border-cream/40 px-5 font-medium hover:bg-cream/10">{food.serving_label === `${food.serving_grams} g` ? food.serving_label : `${food.serving_label} (${food.serving_grams} g)`}</button>
      {food.serving_grams !== 100 && <button type="button" onClick={() => change('100')} className="min-h-12 rounded-full border border-cream/40 px-5 font-medium hover:bg-cream/10">100 g</button>}
      {!valid && <p role="alert" className="w-full text-saffron">Enter 1 to 2000 grams. Showing {grams} g.</p>}
    </div>
  )
}

export default function FoodDetailPage() {
  const { id } = useParams()
  const { picked, toggle } = useCompare()
  const meta = useRequest('meta', getFoodMeta)
  const { data, error, loading, retry } = useRequest(id, (signal) => getFood(id, signal))
  const [grams, setGrams] = useState(null)
  useEffect(() => setGrams(null), [id])

  if (error?.status === 404 || error?.status === 422) return <div className="glass max-w-lg rounded-card p-8"><h1 className="text-3xl">We could not find that food</h1><Button to="/foods" className="mt-5">Back to foods</Button></div>
  if (error || meta.error) return <LoadError message={(error ?? meta.error).message} onRetry={() => { retry(); meta.retry() }} />
  if (!data || loading || !meta.data) return <Loader label="Loading food" />
  const food = data
  const portion = grams ?? food.serving_grams
  const isPicked = picked.some((f) => f.id === food.id)
  const facts = [categories[food.category][0], food.diet ? dietNames[food.diet] : 'Diet not known', costNames[food.cost_level]].filter(Boolean)
  return (
    <article key={food.id} className="mx-auto max-w-6xl">
      <title>{`${food.name} | Vitamin Rush`}</title>
      <Link to="/foods" className="inline-flex min-h-11 items-center gap-2 font-medium underline-offset-4 hover:underline"><ArrowLeft aria-hidden="true" className="size-5" />All foods</Link>
      <header className="mt-3 flex flex-wrap items-center gap-6">
        <FoodImage food={food} className="size-28 sm:size-36" />
        <div className="min-w-0 flex-1 basis-60">
          <h1 className="text-4xl break-words sm:text-5xl">{food.name}</h1>
          {food.aliases.length > 0 && <p className="mt-2 text-lg text-cream/80">{food.aliases.join(', ')}</p>}
          <ul className="mt-3 flex flex-wrap gap-2 text-sm">{facts.map((f) => <li key={f} className="rounded-full border border-cream/35 px-3 py-1">{f}</li>)}</ul>
        </div>
        <Button variant="outline" aria-pressed={isPicked} disabled={!isPicked && picked.length >= MAX_COMPARE} onClick={() => toggle(food)} className="disabled:opacity-40">{isPicked ? 'Remove from compare' : 'Add to compare'}</Button>
      </header>
      {food.conflict && <div className="mt-6 rounded-3xl border border-saffron/60 p-5"><Conflict className="text-base">{food.conflict}</Conflict></div>}

      <section aria-labelledby="nutrition-title" className="mt-10">
        <h2 id="nutrition-title" className="text-3xl">Nutrition</h2>
        <div className="mt-4 mb-5"><Portion food={food} grams={portion} setGrams={setGrams} /></div>
        <NutrientTable food={food} grams={portion} meta={meta.data} />
        <div className="mt-4 space-y-1 text-sm text-cream/80">
          <p>{meta.data.daily_value_note}</p>
          {food.fortified.length > 0 && <p>* Probably too high for food made in India. {food.fortified.includes('sugars') ? 'The source seems to count the whey that is normally drained away, and US milk has added vitamins.' : 'US products often have added vitamins or minerals.'} We do not use these values for suggestions.</p>}
        </div>
      </section>

      <section aria-labelledby="swaps-title" className="mt-12">
        <h2 id="swaps-title" className="mb-5 text-3xl">Swap it for</h2>
        <SwapList foodId={food.id} meta={meta.data} />
      </section>

      <section aria-label="Allergens and source" className="mt-12 grid gap-4 md:grid-cols-2">
        <div className="rounded-card bg-curry p-6"><h2 className="text-xl">Allergens</h2><p className="mt-2 font-medium">{food.allergens.length ? `Contains or may contain ${food.allergens.join(', ')}` : 'None listed'}</p><p className="mt-2 text-sm">{food.allergen_note}</p></div>
        <div className="glass rounded-card p-6"><h2 className="text-xl">Where the numbers come from</h2><p className="mt-2"><a href={food.source_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 font-medium underline underline-offset-4">{food.source_name}<ExternalLink aria-hidden="true" className="size-4" /></a></p><p className="mt-1">Listed there as "{food.description}"</p><p className="mt-2 text-sm text-cream/80">{food.source_note}</p></div>
      </section>
    </article>
  )
}
