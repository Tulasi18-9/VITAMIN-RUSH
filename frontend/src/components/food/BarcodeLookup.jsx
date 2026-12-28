import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { findBarcode } from '../../services/foods'
import Button from '../common/Button'
import Field from '../common/Field'

export default function BarcodeLookup() {
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const navigate = useNavigate()

  async function submit(event) {
    event.preventDefault()
    const digits = code.replace(/\s/g, '')
    if (!/^\d{8,14}$/.test(digits)) return setError('Enter the 8 to 14 digits printed under the barcode')
    setBusy(true)
    setError('')
    try {
      navigate(`/foods/${(await findBarcode(digits)).id}`)
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }
  return (
    <section aria-labelledby="barcode-title" className="mt-10 grid gap-6 rounded-card bg-cream p-7 text-forest md:grid-cols-2 md:items-center">
      <div><h2 id="barcode-title" className="text-2xl">Got a packet?</h2><p className="mt-2">Type its barcode to look it up on <a href="https://world.openfoodfacts.org" target="_blank" rel="noreferrer" className="font-semibold underline underline-offset-4">Open Food Facts</a>, a free database run by volunteers.</p></div>
      <form noValidate onSubmit={submit} className="space-y-3">
        <Field label="Barcode number" inputMode="numeric" autoComplete="off" maxLength={20} value={code} error={error} onChange={(e) => { setCode(e.target.value); setError('') }} />
        <Button type="submit" variant="dark" disabled={busy} className="disabled:opacity-60">{busy ? 'Looking it up' : 'Look up'}</Button>
      </form>
    </section>
  )
}
