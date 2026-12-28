import { Flame } from 'lucide-react'
import { countDays, streakNames } from '../../utils/tracking'

export default function Streaks({ streaks }) {
  return (
    <section aria-labelledby="streaks" className="rounded-card bg-saffron p-6 text-forest">
      <h2 id="streaks" className="flex items-center justify-between text-2xl">Streaks<Flame aria-hidden="true" className="size-7" /></h2>
      {streaks.length === 0 ? <p className="mt-3">No streaks yet. Log a meal or tick a habit to start one.</p> : (
        <ul className="mt-3 divide-y divide-forest/20">{streaks.map((s) => <li key={s.id} className="flex flex-wrap items-baseline justify-between gap-x-4 py-3"><span className="font-semibold">{streakNames[s.id]}</span><span><span className="font-display text-xl font-semibold">{countDays(s.current)}</span> <span className="text-sm">best {s.best}</span></span></li>)}</ul>
      )}
    </section>
  )
}
