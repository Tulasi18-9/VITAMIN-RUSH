import { FileUp } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { uploadReport } from '../../services/reports'

const MAX_BYTES = 10 * 1024 * 1024
const TYPES = ['application/pdf', 'image/jpeg', 'image/png']

function problemWith(files) {
  if (files.length > 1) return 'Upload one report at a time.'
  if (!TYPES.includes(files[0].type)) return 'Upload a PDF, JPG or PNG file.'
  if (files[0].size === 0) return 'This file is empty.'
  return files[0].size > MAX_BYTES ? 'This file is larger than 10 MB.' : ''
}

export default function UploadBox() {
  const [busy, setBusy] = useState(false)
  const [over, setOver] = useState(false)
  const [error, setError] = useState('')
  const controller = useRef(null)
  const navigate = useNavigate()
  useEffect(() => () => controller.current?.abort(), [])

  async function send(files) {
    if (busy || !files.length) return
    const problem = problemWith(files)
    setError(problem)
    if (problem) return
    controller.current = new AbortController()
    setBusy(true)
    try {
      navigate(`/reports/${(await uploadReport(files[0], controller.current.signal)).id}`)
    } catch (e) {
      if (e.name === 'AbortError') return
      setError(e.message)
      setBusy(false)
    }
  }

  return (
    <section aria-label="Upload a report">
      <label
        onDragOver={(e) => { e.preventDefault(); setOver(true) }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); send([...e.dataTransfer.files]) }}
        className={`grid cursor-pointer justify-items-center gap-3 rounded-card border-2 border-dashed border-forest/50 p-8 text-center text-forest outline-offset-4 outline-turmeric has-focus-visible:outline-3 sm:p-12 ${over ? 'bg-saffron' : 'bg-cream'}`}
      >
        {busy ? <span aria-hidden="true" className="size-12 animate-spin rounded-full border-4 border-curry/25 border-t-curry" /> : <FileUp aria-hidden="true" className="size-12" strokeWidth={1.6} />}
        <span className="font-display text-2xl font-semibold">{busy ? 'Reading your report' : 'Choose a lab report'}</span>
        <span>{busy ? 'Scans and photos can take up to a minute' : 'PDF, JPG or PNG, up to 10 MB, in English'}</span>
        <input type="file" accept=".pdf,.jpg,.jpeg,.png" disabled={busy} onChange={(e) => { send([...e.target.files]); e.target.value = '' }} className="sr-only" />
      </label>
      <p role="status" className="sr-only">{busy ? 'Reading your report' : ''}</p>
      {error && <p role="alert" className="mt-4 rounded-3xl border border-saffron/60 p-5 text-saffron">{error}</p>}
      <p className="mt-4 max-w-2xl text-sm text-cream/80">We never save the file itself. Only the results, the lines they came from and the date are saved to your account.</p>
    </section>
  )
}
