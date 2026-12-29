import { useState } from 'react'
import { Link } from 'react-router-dom'
import Button from '../components/common/Button'
import LoadError from '../components/common/LoadError'
import Loader from '../components/common/Loader'
import Stepper from '../components/common/Stepper'
import DayView from '../components/planner/DayView'
import GroceryList from '../components/planner/GroceryList'
import useRequest from '../hooks/useRequest'
import { addGrocery, changeFood, deleteGrocery, generateWeek, getWeek, replaceMeal, tickGrocery } from '../services/meals'
import { getProfile } from '../services/profile'
import { reportDate } from '../utils/reports'
import { formatDay, todayIndex, weekStart } from '../utils/week'

const pill = 'min-h-11 shrink-0 rounded-full border border-cream/35 px-5 font-medium hover:bg-cream/10 aria-pressed:border-turmeric aria-pressed:bg-turmeric aria-pressed:text-forest'
const MAX_WEEKS = 4

function Week({ start, loaded, guide, isThisWeek }) {
  const [plan, setPlan] = useState(loaded)
  const [day, setDay] = useState(isThisWeek ? todayIndex() : 0)
  const [view, setView] = useState('meals')
  const [asking, setAsking] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  /** Runs one change at a time. Returns the error message, if any. */
  async function run(action, apply = setPlan) {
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
  const generate = (reportId) => { setAsking(false); run(() => generateWeek(start, reportId)) }
  const setRows = (change) => setPlan((p) => ({ ...p, grocery: change(p.grocery) }))
  async function tick(row, bought) {
    const mark = (value) => setRows((rows) => rows.map((r) => (r.id === row.id ? { ...r, bought: value } : r)))
    mark(bought)
    setError('')
    try { await tickGrocery(row.id, bought) } catch (e) { mark(!bought); setError(e.message) }
  }
  const alert = error && <p role="alert" className="mt-5 rounded-3xl border border-saffron/60 p-5 text-saffron">{error}</p>

  if (!plan) {
    return (
      <section className="mt-8 max-w-2xl rounded-card bg-cream p-8 text-forest">
        <h2 className="text-2xl">No plan for this week yet</h2>
        <p className="mt-2">We pick 28 meals that fit your diet, allergies, restrictions, goals and budget. You can change any of them.</p>
        <Button variant="dark" disabled={busy} onClick={() => generate()} className="mt-5 disabled:opacity-60">{busy ? 'Planning your week' : 'Plan this week'}</Button>
        {error && <p role="alert" className="mt-4 font-semibold text-beet">{error}</p>}
      </section>
    )
  }
  const foods = new Map(plan.foods.map((f) => [f.id, f]))
  return (
    <div aria-busy={busy}>
      <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
        <div role="group" aria-label="Show" className="flex gap-2">{[['meals', 'Meals'], ['grocery', 'Grocery list']].map(([id, label]) => <button key={id} type="button" aria-pressed={view === id} onClick={() => setView(id)} className={pill}>{label}</button>)}</div>
        {!asking && <Button variant="outline" disabled={busy} onClick={() => setAsking(true)}>Make a new plan</Button>}
      </div>
      {asking && <div role="group" aria-label="Make a new plan" className="mt-4 rounded-card bg-cream p-6 text-forest"><p className="font-semibold">Replace every meal this week? Your own grocery additions stay, but the ticks are cleared.</p><div className="mt-4 flex flex-wrap gap-3"><Button variant="dark" autoFocus onClick={() => generate(plan.report?.id)}>{plan.report ? 'Yes, and keep following my report' : 'Yes, replace them'}</Button>{plan.report && <Button variant="dark" onClick={() => generate()}>Yes, without the report</Button>}<Button variant="outline" onClick={() => setAsking(false)}>Keep this plan</Button></div></div>}
      {alert}
      {plan.report && <p className="mt-6 max-w-3xl rounded-card bg-curry p-6">This plan follows <Link to={`/reports/${plan.report.id}`} className="font-semibold underline underline-offset-4">your report ({reportDate(plan.report)})</Link>{plan.report.aims.length > 0 && <>, for {plan.report.aims.join(', ')}</>}. Foods you choose yourself are not checked against it.</p>}
      {view === 'meals' ? (
        <>
          <div role="group" aria-label="Day" className="mt-6 flex gap-2 overflow-x-auto pb-2">{plan.days.map((d) => <button key={d.day} type="button" aria-pressed={day === d.day} onClick={() => setDay(d.day)} className={pill}>{formatDay(d.date, { weekday: 'short', day: 'numeric' })}</button>)}</div>
          <DayView day={plan.days[day]} foods={foods} guide={guide} busy={busy} onReplace={(slot) => run(() => replaceMeal(plan.id, day, slot))} onChange={(item, food) => run(() => changeFood(item, food))} />
          <ul className="mt-6 max-w-3xl space-y-1 text-sm text-cream/80">{plan.notes.map((n) => <li key={n}>{n}</li>)}</ul>
        </>
      ) : <GroceryList rows={plan.grocery} busy={busy} onTick={tick} onAdd={(name) => run(() => addGrocery(plan.id, name))} onDelete={(row) => run(() => deleteGrocery(row.id), () => setRows((rows) => rows.filter((r) => r.id !== row.id)))} />}
    </div>
  )
}

export default function PlannerPage() {
  const [offset, setOffset] = useState(0)
  const start = weekStart(offset)
  const profile = useRequest('profile', getProfile)
  const { data, error, loading, retry } = useRequest(start, (signal) => getWeek(start, signal))
  const problem = error ?? profile.error
  const name = offset === 0 ? 'This week' : offset === 1 ? 'Next week' : `Week of ${formatDay(start, { day: 'numeric', month: 'long' })}`
  return (
    <div className="mx-auto max-w-6xl">
      <title>Meal planner | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">Weekly meal planner</h1>
      <div className="mt-6"><Stepper unit="week" name={name} onEarlier={() => setOffset(offset - 1)} onLater={() => setOffset(offset + 1)} canGoEarlier={offset > -MAX_WEEKS} canGoLater={offset < MAX_WEEKS} /></div>
      {problem ? <div className="mt-8"><LoadError message={problem.message} onRetry={() => { retry(); profile.retry() }} /></div>
        : loading || !data || !profile.data ? <Loader label="Loading your plan" />
          : !profile.data.diet ? <section className="mt-8 max-w-xl rounded-card bg-cream p-8 text-forest"><h2 className="text-2xl">First, tell us your diet</h2><p className="mt-2">We do not plan meals until we know what you eat and avoid.</p><Button to="/profile" variant="dark" className="mt-5">Complete profile</Button></section>
            : <Week key={start} start={start} loaded={data.plan} guide={profile.data.guide} isThisWeek={offset === 0} />}
    </div>
  )
}
