import { lazy, Suspense } from 'react'
import { useSearchParams } from 'react-router-dom'
import LoadError from '../components/common/LoadError'
import Loader from '../components/common/Loader'
import Stepper from '../components/common/Stepper'
import DayLog from '../components/tracking/DayLog'
import useRequest from '../hooks/useRequest'
import { getFoodMeta } from '../services/foods'
import { getWeek } from '../services/meals'
import { getProfile } from '../services/profile'
import { getAnalytics, getDay } from '../services/tracking'
import { addDays, formatDay, mondayOf, today } from '../utils/week'

const WeekReport = lazy(() => import('../components/tracking/WeekReport'))
const MAX_DAYS = 56
const pill = 'min-h-11 rounded-full border border-cream/35 px-5 font-medium hover:bg-cream/10 aria-pressed:border-turmeric aria-pressed:bg-turmeric aria-pressed:text-forest'

/** The plan and the daily guide are conveniences. If they cannot load, logging still works. */
const loadDay = async (date, signal) => {
  const [day, week, profile] = await Promise.all([getDay(date, signal), getWeek(mondayOf(date), signal).catch(() => null), getProfile(signal).catch(() => null)])
  return { day, plan: week?.plan ?? null, guide: profile?.guide ?? null }
}

function Results({ request, meta, children }) {
  const problem = request.error ?? meta.error
  if (problem) return <div className="mt-8"><LoadError message={problem.message} onRetry={() => { request.retry(); meta.retry() }} /></div>
  if (request.loading || !request.data || !meta.data) return <Loader label="Loading your log" />
  return children(request.data, meta.data)
}

function Day({ date, meta }) {
  const request = useRequest(date, (signal) => loadDay(date, signal))
  return <Results request={request} meta={meta}>{(data, info) => <DayLog key={date} loaded={data.day} plan={data.plan} guide={data.guide} meta={info} />}</Results>
}

function Week({ start, now, meta }) {
  const request = useRequest(start, (signal) => getAnalytics(start, now, signal))
  return <Results request={request} meta={meta}>{(data, info) => <Suspense fallback={<Loader label="Drawing your week" />}><WeekReport data={data} meta={info} /></Suspense>}</Results>
}

export default function TrackingPage() {
  const [params, setParams] = useSearchParams()
  const meta = useRequest('meta', getFoodMeta)
  const now = today()
  const first = addDays(now, -MAX_DAYS)
  const asked = params.get('date') ?? now
  const date = /^\d{4}-\d{2}-\d{2}$/.test(asked) && asked >= first && asked <= now && addDays(asked, 0) === asked ? asked : now
  const isWeek = params.get('view') === 'week'
  const go = (day, week = isWeek) => setParams({ ...(week && { view: 'week' }), ...(day !== now && { date: day }) }, { replace: true, preventScrollReset: true })
  const start = mondayOf(date)
  const thisWeek = mondayOf(now)
  const move = (days) => { const next = addDays(date, days); go(next > now ? now : next < first ? first : next) }
  const dayName = date === now ? 'Today' : date === addDays(now, -1) ? 'Yesterday' : formatDay(date, { weekday: 'short', day: 'numeric', month: 'long' })
  const weekName = start === thisWeek ? 'This week' : start === addDays(thisWeek, -7) ? 'Last week' : `Week of ${formatDay(start, { day: 'numeric', month: 'long' })}`
  return (
    <div className="mx-auto max-w-6xl">
      <title>Daily tracking | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">Daily tracking</h1>
      <div className="mt-6 flex flex-wrap items-center justify-between gap-4">
        <div role="group" aria-label="Show" className="flex gap-2"><button type="button" aria-pressed={!isWeek} onClick={() => go(date, false)} className={pill}>Day</button><button type="button" aria-pressed={isWeek} onClick={() => go(date, true)} className={pill}>Week</button></div>
        {isWeek ? <Stepper unit="week" name={weekName} onEarlier={() => move(-7)} onLater={() => move(7)} canGoEarlier={start > mondayOf(first)} canGoLater={start < thisWeek} />
          : <Stepper unit="day" name={dayName} onEarlier={() => move(-1)} onLater={() => move(1)} canGoEarlier={date > first} canGoLater={date < now} />}
      </div>
      {isWeek ? <Week start={start} now={now} meta={meta} /> : <Day date={date} meta={meta} />}
    </div>
  )
}
