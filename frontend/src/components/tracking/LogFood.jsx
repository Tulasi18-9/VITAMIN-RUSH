import { useId, useState } from 'react'
import { Link } from 'react-router-dom'
import { logFoods } from '../../services/tracking'
import { slotNow, slots } from '../../utils/tracking'
import { today } from '../../utils/week'
import Button from '../common/Button'

/** Adds the portion being looked at to today's log. */
export default function LogFood({ food, grams }) {
  const id = useId()
  const [slot, setSlot] = useState(slotNow)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState(null)
  async function add() {
    setBusy(true)
    setMessage(null)
    try {
      await logFoods(today(), slot, [{ food_id: food.id, grams }])
      setMessage({ done: `Added ${grams} g to today's ${slots[slot].toLowerCase()}.` })
    } catch (e) { setMessage({ error: e.message }) }
    setBusy(false)
  }
  return (
    <div className="flex flex-wrap items-end gap-3">
      <div><label htmlFor={id} className="mb-1.5 block font-semibold">Did you eat this today?</label><select id={id} value={slot} onChange={(e) => { setSlot(e.target.value); setMessage(null) }} className="min-h-12 rounded-2xl bg-cream px-4 text-base text-forest">{Object.entries(slots).map(([key, name]) => <option key={key} value={key}>{name}</option>)}</select></div>
      <Button disabled={busy} onClick={add} className="disabled:opacity-60">Add to today</Button>
      <p role="status" className="min-h-6 w-full">{message?.done && <>{message.done} <Link to="/tracking" className="font-semibold underline underline-offset-4">See your day</Link></>}</p>
      {message?.error && <p role="alert" className="w-full text-saffron">{message.error}</p>}
    </div>
  )
}
