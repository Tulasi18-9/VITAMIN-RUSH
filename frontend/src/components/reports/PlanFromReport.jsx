import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { generateWeek, getWeek } from '../../services/meals'
import { weekStart } from '../../utils/week'
import Button from '../common/Button'

/** Makes this week's meal plan follow the report. Asks first when there is a plan to replace. */
export default function PlanFromReport({ reportId }) {
  const navigate = useNavigate()
  const [asking, setAsking] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function make(replace) {
    setBusy(true)
    setError('')
    try {
      if (!replace && (await getWeek(weekStart())).plan) setAsking(true)
      else {
        await generateWeek(weekStart(), reportId)
        return navigate('/planner')
      }
    } catch (e) { setError(e.message) }
    setBusy(false)
  }
  return (
    <div className="mt-6 max-w-3xl rounded-card bg-cream p-8 text-forest">
      <h3 className="text-2xl">Want a full week of meals?</h3>
      {asking ? (
        <div role="group" aria-label="Replace this week's plan">
          <p className="mt-2 font-semibold">You already have a meal plan for this week. Replace all of its meals?</p>
          <p className="mt-1">Your own grocery additions stay, but the ticks are cleared.</p>
          <div className="mt-5 flex flex-wrap gap-3"><Button variant="dark" autoFocus disabled={busy} onClick={() => make(true)} className="disabled:opacity-60">{busy ? 'Planning your week' : 'Yes, replace them'}</Button><Button variant="outline" disabled={busy} onClick={() => setAsking(false)}>Keep my plan</Button></div>
        </div>
      ) : (
        <>
          <p className="mt-2">We plan breakfast, lunch, snack and dinner for this week around this report, your diet, allergies and budget.</p>
          <Button variant="dark" disabled={busy} onClick={() => make(false)} className="mt-5 disabled:opacity-60">{busy ? 'Planning your week' : 'Make my meal plan from this report'}</Button>
        </>
      )}
      {error && <p role="alert" className="mt-4 font-semibold text-beet">{error}</p>}
    </div>
  )
}
