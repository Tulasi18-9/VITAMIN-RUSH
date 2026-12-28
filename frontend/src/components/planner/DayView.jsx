import { RefreshCw } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { formatAmount, formatRange } from '../../utils/foods'
import { slots } from '../../utils/tracking'
import { Conflict } from '../food/FoodCard'
import FoodImage from '../food/FoodImage'
import FoodSearch from '../food/FoodSearch'

const totals = { energy: ['Calories', 'kcal'], protein: ['Protein', 'g'], fibre: ['Fibre', 'g'], iron: ['Iron', 'mg'], calcium: ['Calcium', 'mg'] }
/** "1 bowl (150 g)", or "1.5 × 1 bowl (225 g)" when the portion was sized to the daily guide. */
function portion(food, grams) {
  if (food.serving_label === `${grams} g`) return food.serving_label
  const times = Number((grams / food.serving_grams).toFixed(2))
  return `${times === 1 ? '' : `${times} × `}${food.serving_label} (${Math.round(grams)} g)`
}

function GuideLine({ guide, energy }) {
  const amount = energy?.amount
  if (!guide || amount == null) return null
  const side = amount < guide.energy_low ? 'below' : amount > guide.energy_high ? 'above' : null
  return <p className="mt-4 text-sm">Your daily guide is {formatRange(guide)}. {side ? `This day is ${side} it. ${side === 'below' ? 'Add a snack or a larger portion' : 'Take smaller portions'}, or make a new plan.` : 'This day fits it.'}</p>
}

function MealItem({ item, food, busy, onChange }) {
  const [choosing, setChoosing] = useState(false)
  return (
    <li className="py-4">
      <div className="flex items-center gap-4">
        <FoodImage food={food} className="size-12" />
        <div className="min-w-0 flex-1"><Link to={`/foods/${food.id}`} className="font-semibold underline-offset-4 hover:underline">{food.name}</Link><p className="text-sm text-cream/75">{portion(food, item.grams)}</p></div>
        <button type="button" aria-expanded={choosing} disabled={busy} onClick={() => setChoosing(!choosing)} className="min-h-11 rounded-full px-3 text-sm font-semibold underline underline-offset-4 hover:bg-cream/10 disabled:opacity-50">{choosing ? 'Cancel' : 'Change'}<span className="sr-only"> {food.name}</span></button>
      </div>
      {food.conflict && <Conflict className="mt-2">{food.conflict}</Conflict>}
      {choosing && <div className="mt-4"><FoodSearch label={`Instead of ${food.name}`} onPick={(f) => { setChoosing(false); onChange(item.id, f.id) }} /></div>}
    </li>
  )
}

export default function DayView({ day, foods, guide, busy, onReplace, onChange }) {
  const partial = day.totals.some((t) => t.partial)
  const high = day.totals.some((t) => t.high)
  return (
    <>
      <div className="mt-6 grid items-start gap-4 lg:grid-cols-2">
        {day.meals.map(({ slot, items }) => (
          <section key={slot} aria-label={slots[slot]} className="glass rounded-card p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-2xl">{slots[slot]}</h2>
              <button type="button" disabled={busy} onClick={() => onReplace(slot)} className="flex min-h-11 items-center gap-2 rounded-full border border-cream/40 px-4 text-sm font-semibold hover:bg-cream/10 disabled:opacity-50"><RefreshCw aria-hidden="true" className="size-4" />Different {slots[slot].toLowerCase()}</button>
            </div>
            {items.length === 0 ? <p className="mt-4 text-cream/80">None of our foods fit your profile here.</p> : <ul className="mt-2 divide-y divide-cream/15">{items.map((item) => <MealItem key={item.id} item={item} food={foods.get(item.food_id)} busy={busy} onChange={onChange} />)}</ul>}
          </section>
        ))}
      </div>
      <section aria-label="Day total" className="mt-4 rounded-card bg-curry p-6">
        <h2 className="text-xl">Whole day, in these portions</h2>
        <dl className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-5">{day.totals.map((t) => <div key={t.nutrient}><dt className="text-sm">{totals[t.nutrient][0]}</dt><dd className="font-display text-xl font-semibold">{t.partial && t.amount !== null && 'at least '}{formatAmount(t.amount, totals[t.nutrient][1])}{t.high && ' *'}</dd></div>)}</dl>
        <GuideLine guide={guide} energy={day.totals.find((t) => t.nutrient === 'energy')} />
        {(partial || high) && <p className="mt-4 text-sm">{partial && '"At least" means some foods have no value in our sources. '}{high && '* Includes a value that is probably too high for food made in India.'}</p>}
      </section>
    </>
  )
}
