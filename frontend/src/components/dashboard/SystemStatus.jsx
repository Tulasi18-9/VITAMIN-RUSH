import { RefreshCw } from 'lucide-react'
import useSystemStatus from '../../hooks/useSystemStatus'

const headings = { loading: 'Checking connection', ready: 'Everything is connected', degraded: 'The database needs attention', offline: 'The server is offline' }

export default function SystemStatus() {
  const { phase, data, error, retry } = useSystemStatus()
  const loading = phase === 'loading'
  const rows = [
    ['Server', loading ? 'Checking' : phase === 'offline' ? 'Offline' : 'Online'],
    ['Database', loading ? 'Checking' : data ? (data.database === 'connected' ? 'Connected' : 'Unreachable') : 'Unknown'],
    ['Database setup', loading ? 'Checking' : data ? (data.schema_revision ? `Version ${data.schema_revision}` : 'Not ready') : 'Unknown'],
  ]
  return (
    <section aria-labelledby="status-title" className="rounded-card bg-cream p-7 text-forest">
      <div className="flex items-center justify-between gap-3">
        <h2 id="status-title" role="status" className="flex items-center gap-3 text-xl">
          <span aria-hidden="true" className={`size-3 shrink-0 rounded-full ${phase === 'ready' ? 'bg-curry' : 'bg-turmeric ring-2 ring-forest'} ${loading ? 'animate-pulse' : ''}`} />{headings[phase]}
        </h2>
        <button type="button" onClick={retry} disabled={loading} aria-label="Check connection again" className="grid size-11 shrink-0 place-items-center rounded-full border border-forest hover:bg-saffron disabled:opacity-50"><RefreshCw aria-hidden="true" className={`size-5 ${loading ? 'animate-spin' : ''}`} /></button>
      </div>
      {error && <p role="alert" className="mt-4">{error}</p>}
      <dl className="mt-5 divide-y divide-forest/20">{rows.map(([label, value]) => <div key={label} className="flex justify-between gap-4 py-3"><dt>{label}</dt><dd className="font-semibold">{value}</dd></div>)}</dl>
    </section>
  )
}
