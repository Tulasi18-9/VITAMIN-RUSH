import { FileUp } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { uploadReport } from '../../services/reports'
import FileDrop from '../common/FileDrop'

const TYPES = { 'application/pdf': '.pdf', 'image/jpeg': '.jpg,.jpeg', 'image/png': '.png' }

export default function UploadBox() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const controller = useRef(null)
  const navigate = useNavigate()
  useEffect(() => () => controller.current?.abort(), [])

  async function send(file) {
    controller.current = new AbortController()
    setBusy(true)
    try {
      navigate(`/reports/${(await uploadReport(file, controller.current.signal)).id}`)
    } catch (e) {
      if (e.name === 'AbortError') return
      setError(e.message)
      setBusy(false)
    }
  }
  return (
    <section aria-label="Upload a report">
      <FileDrop
        icon={FileUp} title="Choose a lab report" hint="PDF, JPG or PNG, up to 10 MB, in English" types={TYPES} typeError="Upload a PDF, JPG or PNG file."
        busy={busy} busyTitle="Reading your report" busyHint="Scans and photos can take up to a minute" error={error} onError={setError} onFile={send}
      />
      <p className="mt-4 max-w-2xl text-sm text-cream/80">We never save the file itself. Only the results, the lines they came from and the date are saved to your account.</p>
    </section>
  )
}
