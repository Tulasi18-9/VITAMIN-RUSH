import { useState } from 'react'
import { changePortion, logFoods, logWater, removeFood, removeWater, setWaterGoal, tickHabit } from '../../services/tracking'
import { formatRange } from '../../utils/foods'
import { formatTotal, habits, slots, totalNotes } from '../../utils/tracking'
import MealCard from './MealCard'
import WaterCard from './WaterCard'

const shown = ['energy', 'protein', 'carbs', 'fat', 'fibre']

/** `loaded` is the saved day, `plan` the weekly meal plan or null, `guide` the person's daily guide or null. */
export default function DayLog({ loaded, plan, guide: mine, meta }) {
  const [day, setDay] = useState(loaded)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  /** Runs one change at a time. Returns the error message, if any. */
  async function run(action, apply = setDay) {
    setBusy(true)
    setError('')
    try {
      apply(await action())
      return undefined
    } catch (e) {
      setError(e.message)
      return e.message
    } finally {
      setBusy(false)
    }
  }
  const foods = new Map(day.foods.map((f) => [f.id, f]))
  const names = new Map(plan?.foods.map((f) => [f.id, f.name]))
  const planned = (slot) => plan?.days.find((d) => d.date === day.date)?.meals.find((m) => m.slot === slot)?.items.map((i) => ({ ...i, name: names.get(i.food_id) })) ?? []
  const totals = new Map(day.totals.map((t) => [t.nutrient, t]))
  const notes = totalNotes(day.totals.filter((t) => shown.includes(t.nutrient)))
  return (
    <div aria-busy={busy}>
      {error && <p role="alert" className="mt-6 rounded-3xl border border-saffron/60 p-5 text-saffron">{error}</p>}
      <section aria-label="Day total" className="mt-6 rounded-card bg-cream p-6 text-forest">
        <h2 className="text-xl">Eaten so far</h2>
        <dl className="mt-4 grid grid-cols-2 gap-5 sm:grid-cols-5">
          {shown.map((id) => {
            const { label, unit, daily_value: general } = meta.nutrients.find((n) => n.id === id)
            const guide = mine?.[id] ?? general
            const total = totals.get(id)
            const percent = guide && total?.amount != null ? Math.round((total.amount / guide) * 100) : null
            return <div key={id}><dt className="text-sm">{label}</dt><dd><span className="font-display text-xl font-semibold">{formatTotal(total, unit)}</span>{percent !== null && <><span className="block text-sm">{percent}% of {guide} {unit}</span><span aria-hidden="true" className="mt-2 block h-1.5 overflow-hidden rounded-full bg-forest/15"><span className="block h-full rounded-full bg-curry" style={{ width: `${Math.min(percent, 100)}%` }} /></span></>}{id === 'energy' && mine && <span className="block text-sm">guide: {formatRange(mine)}</span>}</dd></div>
          })}
        </dl>
        {day.totals.length > 0 && <p className="mt-4 text-sm">{notes} {mine ? 'Calories and protein are compared with the daily guide from your profile, which is an estimate. The other percentages use US FDA Daily Values, a general guide.' : meta.daily_value_note}</p>}
      </section>
      <div className="mt-4 grid items-start gap-4 lg:grid-cols-[1.5fr_1fr]">
        <div className="grid gap-4">
          {Object.keys(slots).map((slot) => (
            <MealCard
              key={slot} slot={slot} items={day.items.filter((i) => i.slot === slot)} foods={foods} planned={planned(slot)} busy={busy}
              onAdd={(items) => run(() => logFoods(day.date, slot, items))} onChange={(id, grams) => run(() => changePortion(id, grams))} onRemove={(id) => run(() => removeFood(id))}
            />
          ))}
        </div>
        <div className="grid gap-4">
          <WaterCard day={day} busy={busy} onDrink={(ml) => run(() => logWater(day.date, ml))} onUndo={(id) => run(() => removeWater(id))} onGoal={(ml) => run(() => setWaterGoal(ml), () => setDay((d) => ({ ...d, water_goal_ml: ml })))} />
          <fieldset className="glass min-w-0 rounded-card p-6">
            <legend className="sr-only">Habits</legend>
            <p aria-hidden="true" className="font-display text-2xl font-semibold">Habits</p>
            <ul className="mt-3">{Object.entries(habits).map(([id, name]) => <li key={id}><label className="flex min-h-12 cursor-pointer items-center gap-3"><input type="checkbox" checked={day.habits.includes(id)} disabled={busy} onChange={(e) => { const done = e.target.checked; run(() => tickHabit(day.date, id, done)) }} className="size-5 accent-turmeric" />{name}</label></li>)}</ul>
          </fieldset>
        </div>
      </div>
    </div>
  )
}
