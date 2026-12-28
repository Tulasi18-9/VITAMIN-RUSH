import { useState } from 'react'

const MAX_BYTES = 10 * 1024 * 1024

/** A file box for clicking or dropping. `types` maps allowed file types to extensions. onFile only gets files that pass the checks. */
export default function FileDrop({ icon: Icon, title, hint, types, typeError, busy, busyTitle, busyHint, error, onError, onFile, className = 'p-8 sm:p-12' }) {
  const [over, setOver] = useState(false)

  function send(files) {
    if (busy || !files.length) return
    const problem = files.length > 1 ? 'Choose one file at a time.'
      : !(files[0].type in types) ? typeError
        : files[0].size === 0 ? 'This file is empty.'
          : files[0].size > MAX_BYTES ? 'This file is larger than 10 MB.' : ''
    onError(problem)
    if (!problem) onFile(files[0])
  }
  return (
    <>
      <label
        onDragOver={(e) => { e.preventDefault(); setOver(true) }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); send([...e.dataTransfer.files]) }}
        className={`grid cursor-pointer content-center justify-items-center gap-3 rounded-card border-2 border-dashed border-forest/50 text-center text-forest outline-offset-4 outline-turmeric has-focus-visible:outline-3 ${over ? 'bg-saffron' : 'bg-cream'} ${className}`}
      >
        {busy ? <span aria-hidden="true" className="size-12 animate-spin rounded-full border-4 border-curry/25 border-t-curry" /> : <Icon aria-hidden="true" className="size-12" strokeWidth={1.6} />}
        <span className="font-display text-2xl font-semibold">{busy ? busyTitle : title}</span>
        <span>{busy ? busyHint : hint}</span>
        <input type="file" accept={Object.values(types).join(',')} disabled={busy} onChange={(e) => { send([...e.target.files]); e.target.value = '' }} className="sr-only" />
      </label>
      <p role="status" className="sr-only">{busy ? busyTitle : ''}</p>
      {error && <p role="alert" className="mt-4 rounded-3xl border border-saffron/60 p-5 text-saffron">{error}</p>}
    </>
  )
}
