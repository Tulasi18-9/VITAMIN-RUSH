import { Droplets, Undo2 } from 'lucide-react'
import { useId, useState } from 'react'
import { formatWater } from '../../utils/tracking'
import Button from '../common/Button'

const drinks = [['Small glass', 150], ['Glass', 250], ['Bottle', 500]]

function GoalForm({ goal, busy, onSave, onClose }) {
  const id = useId()
  const [text, setText] = useState(goal ? String(goal) : '')
  const [error, setError] = useState('')
  async function save(event) {
    event.preventDefault()
    const ml = Number(text)
    if (!Number.isInteger(ml) || ml < 500 || ml > 5000) return setError('Enter a whole number from 500 to 5000 ml.')
    setError('')
    if (!(await onSave(ml))) onClose()
  }
  return (
    <form onSubmit={save} noValidate className="mt-5 rounded-3xl bg-cream p-5 text-forest">
      <label htmlFor={id} className="block font-semibold">Your daily water goal in ml</label>
      <p id={`${id}-help`} className="mt-1 text-sm">Needs differ with heat, activity and health. If a doctor limits your fluids, follow their advice.</p>
      <input id={id} type="number" inputMode="numeric" value={text} aria-describedby={`${id}-help`} aria-invalid={Boolean(error)} onChange={(e) => setText(e.target.value)} className="mt-3 min-h-12 w-36 rounded-2xl border border-forest bg-white px-4 text-base" />
      {error && <p role="alert" className="mt-2 font-semibold text-beet">{error}</p>}
      <div className="mt-4 flex flex-wrap gap-2"><Button type="submit" variant="dark" disabled={busy}>Save goal</Button>{goal && <Button variant="outline" disabled={busy} onClick={async () => { if (!(await onSave(null))) onClose() }}>Remove goal</Button>}<Button variant="outline" onClick={onClose}>Cancel</Button></div>
    </form>
  )
}

export default function WaterCard({ day, busy, onDrink, onUndo, onGoal }) {
  const [editing, setEditing] = useState(false)
  const goal = day.water_goal_ml
  const last = day.water.at(-1)
  return (
    <section aria-label="Water" className="rounded-card bg-curry p-6">
      <div className="flex items-center justify-between"><h2 className="text-2xl">Water</h2><Droplets aria-hidden="true" className="size-7" /></div>
      <p className="mt-4 font-display text-4xl font-semibold">{last ? formatWater(day.water_ml) : 'None logged'}</p>
      {goal && <><p className="mt-1">{day.water_ml >= goal ? 'You reached your goal of' : 'Your goal is'} {formatWater(goal)}</p><div aria-hidden="true" className="mt-3 h-2 overflow-hidden rounded-full bg-forest/50"><div className="h-full rounded-full bg-cream" style={{ width: `${Math.min((day.water_ml / goal) * 100, 100)}%` }} /></div></>}
      <div className="mt-5 flex flex-wrap gap-2">{drinks.map(([name, ml]) => <Button key={ml} disabled={busy} onClick={() => onDrink(ml)} className="px-4! disabled:opacity-60">{name}, {ml} ml</Button>)}</div>
      <div className="mt-3 flex flex-wrap gap-x-5">
        {last && <button type="button" disabled={busy} onClick={() => onUndo(last.id)} className="flex min-h-11 items-center gap-2 font-semibold underline underline-offset-4"><Undo2 aria-hidden="true" className="size-4" />Undo last {last.ml} ml</button>}
        {!editing && <button type="button" onClick={() => setEditing(true)} className="min-h-11 font-semibold underline underline-offset-4">{goal ? 'Change goal' : 'Set a goal'}</button>}
      </div>
      {editing && <GoalForm goal={goal} busy={busy} onSave={onGoal} onClose={() => setEditing(false)} />}
    </section>
  )
}
