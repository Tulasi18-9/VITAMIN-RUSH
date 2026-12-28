import { Beef, Droplets, Flame, Wheat } from 'lucide-react'
import Button from '../components/common/Button'
import EmptyMetric from '../components/dashboard/EmptyMetric'
import SystemStatus from '../components/dashboard/SystemStatus'
import { useAuth } from '../context/AuthContext'
import { modules } from '../utils/modules'

const metrics = [
  { name: 'Calories', icon: Flame, className: 'bg-turmeric text-forest' },
  { name: 'Protein', icon: Beef, className: 'bg-leaf text-forest' },
  { name: 'Carbohydrates', icon: Wheat, className: 'bg-saffron text-forest' },
  { name: 'Water', icon: Droplets, className: 'bg-curry' },
]

function greeting(hour = new Date().getHours()) {
  return hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'
}

export default function DashboardPage() {
  const { user } = useAuth()
  const phases = [...new Set(modules.filter((m) => !m.path).map((m) => m.phase))].sort()
  return (
    <div className="mx-auto max-w-6xl">
      <title>Dashboard | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">{greeting()}, {user.full_name.split(' ')[0]}</h1>
      <p className="mt-3 max-w-2xl text-lg text-cream/80">Your numbers will appear here once daily tracking arrives in Phase 6.</p>
      {!user.profile_complete && (
        <section aria-labelledby="finish-title" className="mt-8 flex flex-wrap items-center justify-between gap-5 rounded-card bg-cream p-7 text-forest">
          <div><h2 id="finish-title" className="text-2xl">Finish your profile</h2><p className="mt-1">Add your age, diet and at least one goal so suggestions can fit you.</p></div>
          <Button to="/profile" variant="dark">Complete profile</Button>
        </section>
      )}
      <div className="mt-6 flex flex-wrap gap-3"><Button to="/for-you">See foods for you</Button><Button to="/planner" variant="outline">Plan my week</Button><Button to="/reports" variant="outline">Read a report</Button><Button to="/foods" variant="outline">Explore foods</Button></div>
      <section aria-label="Today" className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{metrics.map((m) => <EmptyMetric key={m.name} {...m} />)}</section>
      <div className="mt-4 grid items-start gap-4 lg:grid-cols-[1.4fr_1fr]">
        <section aria-labelledby="next-title" className="glass rounded-card p-7">
          <h2 id="next-title" className="text-2xl">What gets added next</h2>
          <ol className="mt-5 divide-y divide-cream/15">
            {phases.map((phase) => (
              <li key={phase} className="grid gap-1 py-4 sm:grid-cols-[6rem_1fr]">
                <span className="font-display font-semibold text-turmeric">Phase {phase}</span>
                <span>{modules.filter((m) => m.phase === phase && !m.path).map((m) => m.name).join(', ')}</span>
              </li>
            ))}
          </ol>
        </section>
        <SystemStatus />
      </div>
    </div>
  )
}
