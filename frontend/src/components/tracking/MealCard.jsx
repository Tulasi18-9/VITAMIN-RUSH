import { Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { getFood } from '../../services/foods'
import { formatAmount, inPortion } from '../../utils/foods'
import { slots } from '../../utils/tracking'
import Button from '../common/Button'
import { Conflict } from '../food/FoodCard'
import FoodImage from '../food/FoodImage'
import FoodSearch from '../food/FoodSearch'
import Portion from '../food/Portion'

function Eaten({ item, food, busy, onChange, onRemove }) {
  const [editing, setEditing] = useState(false)
  const [grams, setGrams] = useState(item.grams)
  return (
    <li className="py-4">
      <div className="flex items-center gap-3">
        <FoodImage food={food} className="size-12" />
        <div className="min-w-0 flex-1"><Link to={`/foods/${food.id}`} className="font-semibold underline-offset-4 hover:underline">{food.name}</Link><p className="text-sm text-cream/75">{item.grams} g, {formatAmount(inPortion(food, 'energy', item.grams), 'kcal')}</p></div>
        <button type="button" aria-expanded={editing} disabled={busy} onClick={() => { setGrams(item.grams); setEditing(!editing) }} className="min-h-11 rounded-full px-3 text-sm font-semibold underline underline-offset-4 hover:bg-cream/10 disabled:opacity-50">{editing ? 'Cancel' : 'Edit'}<span className="sr-only"> {food.name}</span></button>
        <button type="button" aria-label={`Remove ${food.name}`} disabled={busy} onClick={() => onRemove(item.id)} className="grid size-11 shrink-0 place-items-center rounded-full hover:bg-cream/10 disabled:opacity-50"><Trash2 aria-hidden="true" className="size-5" /></button>
      </div>
      {food.conflict && <Conflict className="mt-2">{food.conflict}</Conflict>}
      {editing && <div className="mt-4 space-y-4"><Portion food={food} grams={item.grams} setGrams={setGrams} /><Button disabled={busy} onClick={async () => { if (!(await onChange(item.id, grams))) setEditing(false) }}>Save {grams} g</Button></div>}
    </li>
  )
}

function AddFood({ slot, busy, onAdd, onClose }) {
  const [food, setFood] = useState(null)
  const [grams, setGrams] = useState(0)
  const [error, setError] = useState('')
  async function pick({ id }) {
    setError('')
    try { const found = await getFood(id); setGrams(found.serving_grams); setFood(found) } catch (e) { setError(e.message) }
  }
  return (
    <div className="mt-4 space-y-4 border-t border-cream/15 pt-4">
      <FoodSearch label={`What did you have for ${slots[slot].toLowerCase()}?`} onPick={pick} />
      {error && <p role="alert" className="text-saffron">{error}</p>}
      {food && <div className="space-y-4"><p className="font-display text-xl font-semibold">{food.name}</p>{food.conflict && <Conflict>{food.conflict}</Conflict>}<Portion key={food.id} food={food} grams={grams} setGrams={setGrams} /></div>}
      <div className="flex flex-wrap gap-3">{food && <Button disabled={busy} onClick={async () => { if (!(await onAdd([{ food_id: food.id, grams }]))) onClose() }}>Add {grams} g</Button>}<Button variant="outline" onClick={onClose}>Cancel</Button></div>
    </div>
  )
}

/** One meal of the day. `planned` holds the foods from the weekly plan, offered only while nothing is logged. */
export default function MealCard({ slot, items, foods, planned, busy, onAdd, onChange, onRemove }) {
  const [adding, setAdding] = useState(false)
  const name = slots[slot]
  return (
    <section aria-label={name} className="glass rounded-card p-6">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-2xl">{name}</h2>
        {!adding && <button type="button" disabled={busy} onClick={() => setAdding(true)} className="flex min-h-11 items-center gap-2 rounded-full border border-cream/40 px-4 text-sm font-semibold hover:bg-cream/10 disabled:opacity-50"><Plus aria-hidden="true" className="size-4" />Add food<span className="sr-only"> to {name.toLowerCase()}</span></button>}
      </div>
      {items.length > 0 ? <ul className="mt-2 divide-y divide-cream/15">{items.map((i) => <Eaten key={i.id} item={i} food={foods.get(i.food_id)} busy={busy} onChange={onChange} onRemove={onRemove} />)}</ul> : !adding && <p className="mt-3 text-cream/80">Nothing logged yet</p>}
      {items.length === 0 && !adding && planned.length > 0 && (
        <div className="mt-4 rounded-3xl bg-curry p-5"><p className="text-sm">On your plan</p><ul className="font-semibold">{planned.map((p) => <li key={p.id}>{p.name}, {p.grams} g</li>)}</ul><Button disabled={busy} onClick={() => onAdd(planned.map(({ food_id, grams }) => ({ food_id, grams })))} className="mt-4">I ate this</Button></div>
      )}
      {adding && <AddFood slot={slot} busy={busy} onAdd={onAdd} onClose={() => setAdding(false)} />}
    </section>
  )
}
