import { slots } from '../../utils/tracking'
import Button from '../common/Button'

/** What the weekly plan says for today, or an invitation to make one. */
export default function TodayPlan({ plan, date }) {
  const names = new Map(plan?.foods.map((f) => [f.id, f.name]))
  const meals = plan?.days.find((d) => d.date === date)?.meals.filter((m) => m.items.length) ?? []
  return (
    <section aria-labelledby="today-plan" className="glass rounded-card p-6">
      <h2 id="today-plan" className="text-2xl">On your plan today</h2>
      {meals.length === 0 ? <><p className="mt-3">You have no plan for today. We can make a week of meals that fits your diet and budget.</p><Button to="/planner" variant="outline" className="mt-5">Plan my week</Button></> : (
        <>
          <dl className="mt-3 divide-y divide-cream/15">{meals.map((m) => <div key={m.slot} className="grid gap-1 py-3 sm:grid-cols-[9rem_1fr]"><dt className="font-semibold">{slots[m.slot]}</dt><dd><ul>{m.items.map((i) => <li key={i.id}>{names.get(i.food_id)}</li>)}</ul></dd></div>)}</dl>
          <Button to="/tracking" variant="outline" className="mt-4">Log what you ate</Button>
        </>
      )}
    </section>
  )
}
