import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { deleteReport } from '../../services/reports'
import Button from '../common/Button'

export default function DeleteReport({ id }) {
  const [asking, setAsking] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  async function remove() {
    setBusy(true)
    try {
      await deleteReport(id)
      navigate('/reports', { replace: true })
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }
  if (!asking) return <Button variant="outline" onClick={() => setAsking(true)}>Delete report</Button>
  return (
    <div role="group" aria-label="Delete report" className="w-full rounded-card bg-cream p-6 text-forest">
      <p className="font-semibold">Delete this report and its results? This cannot be undone.</p>
      <div className="mt-4 flex flex-wrap gap-3"><Button variant="dark" autoFocus disabled={busy} onClick={remove}>{busy ? 'Deleting' : 'Yes, delete it'}</Button><Button variant="outline" onClick={() => setAsking(false)}>Keep it</Button></div>
      {error && <p role="alert" className="mt-3 font-semibold text-beet">{error}</p>}
    </div>
  )
}
