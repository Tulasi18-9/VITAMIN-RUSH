import { Beef, Droplets, Flame, Wheat } from 'lucide-react'
import Button from '../components/common/Button'
import LoadError from '../components/common/LoadError'
import Metric from '../components/dashboard/Metric'
import TodayPlan from '../components/dashboard/TodayPlan'
import Streaks from '../components/tracking/Streaks'
import { useAuth } from '../context/AuthContext'
import useRequest from '../hooks/useRequest'
import { getWeek } from '../services/meals'
import { getAnalytics, getDay } from '../services/tracking'
import { formatTotal, formatWater } from '../utils/tracking'
import { mondayOf, today } from '../utils/week'

const metrics = [
  { id: 'energy', name: 'Calories', unit: 'kcal', icon: Flame, className: 'bg-turmeric text-forest' },
  { id: 'protein', name: 'Protein', unit: 'g', icon: Beef, className: 'bg-leaf text-forest' },
  { id: 'carbs', name: 'Carbohydrates', unit: 'g', icon: Wheat, className: 'bg-saffron text-forest' },
]

function greeting(hour = new Date().getHours()) {
  return hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'
}

function Today({ day }) {
  const goal = day.water_goal_ml
  return (
    <section aria-label="Today" className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {metrics.map(({ id, unit, ...m }) => { const total = day.totals.find((t) => t.nutrient === id); return <Metric key={id} {...m} value={total && formatTotal(total, unit)} note={total?.high ? '* Probably too high for India' : 'Logged today'} /> })}
      <Metric name="Water" icon={Droplets} className="bg-curry" value={day.water.length ? formatWater(day.water_ml) : null} note={goal ? `Your goal is ${formatWater(goal)}` : 'Logged today'} />
    </section>
  )
}

export default function DashboardPage() {
  const { user } = useAuth()
  const now = today()
  const { data, error, retry } = useRequest(now, async (signal) => {
    const start = mondayOf(now)
    const [day, week, planned] = await Promise.all([getDay(now, signal), getAnalytics(start, now, signal), getWeek(start, signal)])
    return { day, week, plan: planned.plan }
  })
  return (
    <div className="mx-auto max-w-6xl">
      <title>Dashboard | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">{greeting()}, {user.full_name.split(' ')[0]}</h1>
      <p className="mt-3 max-w-2xl text-lg text-cream/80">Here is what you have logged today.</p>
      {!user.profile_complete && (
        <section aria-labelledby="finish-title" className="mt-8 flex flex-wrap items-center justify-between gap-5 rounded-card bg-cream p-7 text-forest">
          <div><h2 id="finish-title" className="text-2xl">Finish your profile</h2><p className="mt-1">Add your age, diet and at least one goal so suggestions can fit you.</p></div>
          <Button to="/profile" variant="dark">Complete profile</Button>
        </section>
      )}
      <div className="mt-6 flex flex-wrap gap-3"><Button to="/tracking">Log food or water</Button><Button to="/tracking?view=week" variant="outline">See my week</Button><Button to="/planner" variant="outline">Plan my week</Button><Button to="/for-you" variant="outline">See foods for you</Button><Button to="/reports" variant="outline">Read a report</Button></div>
      {error ? <div className="mt-8"><LoadError message={error.message} onRetry={retry} /></div> : data ? <Today day={data.day} /> : <p role="status" className="mt-8">Loading today's numbers</p>}
      {data && <div className="mt-4 grid items-start gap-4 lg:grid-cols-2"><TodayPlan plan={data.plan} date={now} /><Streaks streaks={data.week.streaks} /></div>}
    </div>
  )
}
