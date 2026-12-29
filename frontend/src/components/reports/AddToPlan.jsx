import { useId, useState } from 'react'
import { Link } from 'react-router-dom'
import { addFood } from '../../services/meals'
import { slots } from '../../utils/tracking'
import { addDays, formatDay, mondayOf, today, todayIndex } from '../../utils/week'
import Button from '../common/Button'

const pick = 'min-h-12 w-full rounded-2xl bg-cream px-4 text-base text-forest'
const dayName = (iso) => formatDay(iso, { weekday: 'long', day: 'numeric', month: 'short' })

/** Puts one portion of a food in a meal of the saved plan, on any of the next seven days. */
export default function AddToPlan({ food }) {
  const id = useId()
  const [open, setOpen] = useState(false)
  const [day, setDay] = useState(today)
  const [slot, setSlot] = useState('lunch')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState(null)
  async function add() {
    setBusy(true)
    setMessage(null)
    try {
      await addFood({ week_start: mondayOf(day), day: todayIndex(new Date(`${day}T00:00`)), slot, food_id: food.id })
      setMessage({ done: `Added to ${slots[slot].toLowerCase()} on ${dayName(day)}.` })
      setOpen(false)
    } catch (e) { setMessage({ error: e.message, noPlan: e.status === 404 }) }
    setBusy(false)
  }
  const plan = (text) => <Link to="/planner" className="font-semibold underline underline-offset-4">{text}</Link>
  return (
    <div className="mt-auto pt-5">
      <Button variant="outline" aria-expanded={open} onClick={() => { setOpen(!open); setMessage(null) }} className="w-full">{open ? 'Cancel' : 'Add to meal plan'}<span className="sr-only">: {food.name}</span></Button>
      {open && (
        <div className="mt-4 space-y-3">
          <div><label htmlFor={`${id}-day`} className="mb-1.5 block font-semibold">Day</label><select id={`${id}-day`} value={day} onChange={(e) => setDay(e.target.value)} className={pick}>{Array.from({ length: 7 }, (_, i) => addDays(today(), i)).map((d) => <option key={d} value={d}>{dayName(d)}</option>)}</select></div>
          <div><label htmlFor={`${id}-slot`} className="mb-1.5 block font-semibold">Meal</label><select id={`${id}-slot`} value={slot} onChange={(e) => setSlot(e.target.value)} className={pick}>{Object.entries(slots).map(([key, name]) => <option key={key} value={key}>{name}</option>)}</select></div>
          <Button disabled={busy} onClick={add} className="w-full disabled:opacity-60">Add one portion</Button>
        </div>
      )}
      <p role="status" className={message?.done ? 'mt-3' : ''}>{message?.done && <>{message.done} {plan('See your plan')}</>}</p>
      {message?.error && <p role="alert" className="mt-3 text-saffron">{message.error} {message.noPlan && plan('Open the planner')}</p>}
    </div>
  )
}
