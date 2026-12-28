import { Check } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { formatTotal, formatWater, habits, slots, totalNotes } from '../../utils/tracking'
import { formatDay, today } from '../../utils/week'
import Streaks from './Streaks'
import WeekChart from './WeekChart'

const TRACKED = ['energy', 'protein', 'carbs', 'fat', 'fibre', 'iron', 'calcium']
const cell = 'py-2.5 text-center sm:px-2'

/** Which meals and habits were done on which day. */
function Ticks({ title, rows, days, isDone }) {
  return (
    <section className="glass min-w-0 overflow-x-auto rounded-card p-6">
      <table className="w-full text-sm">
        <caption className="mb-3 text-left font-display text-xl font-semibold">{title}</caption>
        <thead><tr><td />{days.map((d) => <th key={d.date} scope="col" className={`${cell} font-medium`}><span className="sr-only sm:not-sr-only">{formatDay(d.date, { weekday: 'short' })}</span><span aria-hidden="true" className="sm:hidden">{formatDay(d.date, { weekday: 'narrow' })}</span></th>)}</tr></thead>
        <tbody>{rows.map(([id, name]) => <tr key={id} className="border-t border-cream/15"><th scope="row" className="w-28 py-2.5 pr-2 sm:w-auto text-left font-medium">{name}</th>{days.map((d) => <td key={d.date} className={cell}>{isDone(d, id) ? <><Check aria-hidden="true" className="mx-auto size-5 text-turmeric" strokeWidth={3} /><span className="sr-only">Yes</span></> : <span className="sr-only">No</span>}</td>)}</tr>)}</tbody>
      </table>
    </section>
  )
}

export default function WeekReport({ data, meta }) {
  const [picked, setPicked] = useState('energy')
  const info = new Map(meta.nutrients.map((n) => [n.id, n]))
  const { label, unit, daily_value: guide } = info.get(picked)
  const total = (day, id) => day.totals.find((t) => t.nutrient === id)
  const row = (day, value, text) => ({ day: formatDay(day.date, { weekday: 'short' }), name: formatDay(day.date, { weekday: 'long', day: 'numeric', month: 'long' }), value, text })
  const loggedDays = data.days.filter((d) => d.slots.length)
  const mealCount = loggedDays.reduce((n, d) => n + d.slots.length, 0)
  const waterText = (d) => (d.water_ml === null ? 'Nothing logged' : formatWater(d.water_ml))
  const notes = totalNotes(data.averages)
  const average = data.averages.find((a) => a.nutrient === picked)
  if (!loggedDays.length && !data.water_days && !data.days.some((d) => d.habits.length)) {
    return <div className="mt-6 grid items-start gap-4 lg:grid-cols-2"><section className="rounded-card bg-cream p-8 text-forest"><h2 className="text-2xl">Nothing logged this week</h2><p className="mt-2">Your charts are drawn only from what you log. Add a meal or some water to a day and it will show here.</p></section><Streaks streaks={data.streaks} /></div>
  }
  return (
    <>
      <section aria-label="Daily average" className="mt-6 rounded-card bg-cream p-6 text-forest">
        <h2 className="text-xl">Average on the days you logged</h2>
        <dl className="mt-4 grid grid-cols-2 gap-5 sm:grid-cols-4">
          {data.averages.map((a) => <div key={a.nutrient}><dt className="text-sm">{info.get(a.nutrient).label}</dt><dd className="font-display text-xl font-semibold">{formatTotal(a, info.get(a.nutrient).unit)}</dd></div>)}
          {data.water_average_ml !== null && <div><dt className="text-sm">Water</dt><dd className="font-display text-xl font-semibold">{formatWater(data.water_average_ml)}</dd></div>}
        </dl>
        <p className="mt-4 text-sm">Food logged on {loggedDays.length} of 7 days and water on {data.water_days}. Days without a log are left out, not counted as zero.{data.days.some((d) => d.date === today() && (d.slots.length || d.water_ml)) && ' Today is included and may not be finished.'} {notes}</p>
      </section>
      <div role="group" aria-label="Nutrient in the chart" className="mt-6 flex gap-2 overflow-x-auto pb-2">{TRACKED.map((id) => <button key={id} type="button" aria-pressed={picked === id} onClick={() => setPicked(id)} className="min-h-11 shrink-0 rounded-full border border-cream/35 px-5 font-medium hover:bg-cream/10 aria-pressed:border-turmeric aria-pressed:bg-turmeric aria-pressed:text-forest">{info.get(id).label}</button>)}</div>
      <div className="mt-3 grid gap-4 lg:grid-cols-2">
        <WeekChart
          title={`${label} each day, in ${unit}`} colour="var(--color-turmeric)" line={average ? guide : null}
          note={!average ? 'No values for this week.' : guide ? `Dashed line: general daily value, ${guide.toLocaleString('en-IN')} ${unit}` : 'Taken from the foods you logged'}
          rows={data.days.map((d) => row(d, total(d, picked)?.amount ?? null, formatTotal(total(d, picked), unit)))}
        />
        <WeekChart
          title="Water each day, in ml" colour="var(--color-leaf)" line={data.water_days ? data.water_goal_ml : null}
          note={!data.water_days ? 'No water logged this week.' : data.water_goal_ml ? `Dashed line: your goal, ${data.water_goal_ml.toLocaleString('en-IN')} ml` : 'You have not set a goal'}
          rows={data.days.map((d) => row(d, d.water_ml, waterText(d)))}
        />
      </div>
      <details className="glass mt-4 rounded-card p-6">
        <summary className="min-h-11 content-center font-semibold">See these numbers as a table</summary>
        <div className="mt-3 overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr><th scope="col" className="p-2">Day</th>{TRACKED.map((id) => <th key={id} scope="col" className="p-2">{info.get(id).label}</th>)}<th scope="col" className="p-2">Water</th></tr></thead><tbody>{data.days.map((d) => <tr key={d.date} className="border-t border-cream/15"><th scope="row" className="p-2 whitespace-nowrap">{formatDay(d.date, { weekday: 'short', day: 'numeric' })}</th>{TRACKED.map((id) => <td key={id} className="p-2">{formatTotal(total(d, id), info.get(id).unit)}</td>)}<td className="p-2">{waterText(d)}</td></tr>)}</tbody></table></div>
      </details>
      <div className="mt-4 grid items-start gap-4 lg:grid-cols-2">
        <Ticks title={`${mealCount} ${mealCount === 1 ? 'meal' : 'meals'} logged`} rows={Object.entries(slots)} days={data.days} isDone={(d, id) => d.slots.includes(id)} />
        <Ticks title="Habits" rows={Object.entries(habits)} days={data.days} isDone={(d, id) => d.habits.includes(id)} />
        <Streaks streaks={data.streaks} />
        <section aria-labelledby="eaten" className="glass rounded-card p-6">
          <h2 id="eaten" className="text-2xl">What you ate most</h2>
          {data.foods.length === 0 ? <p className="mt-3">No food logged this week.</p> : <ol className="mt-3 divide-y divide-cream/15">{data.foods.map((f) => <li key={f.food_id} className="flex flex-wrap items-baseline justify-between gap-x-4 py-3"><Link to={`/foods/${f.food_id}`} className="font-semibold underline-offset-4 hover:underline">{f.name}</Link><span className="text-sm text-cream/80">{f.times === 1 ? 'once' : `${f.times} times`}, {Math.round(f.grams).toLocaleString('en-IN')} g in all</span></li>)}</ol>}
        </section>
      </div>
    </>
  )
}
