import { ChevronRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import LoadError from '../components/common/LoadError'
import Loader from '../components/common/Loader'
import Progress from '../components/reports/Progress'
import UploadBox from '../components/reports/UploadBox'
import useRequest from '../hooks/useRequest'
import { listReports } from '../services/reports'
import { countResults, reportDate } from '../utils/reports'

const describe = (r) => `${countResults(r.result_count)}, ${!r.checked ? 'waiting for you to check' : r.outside_count ? `${r.outside_count} outside the printed range` : 'none outside a printed range'}`

export default function ReportsPage() {
  const { data, error, retry } = useRequest('reports', listReports)
  return (
    <div className="mx-auto max-w-4xl">
      <title>Report analyzer | Vitamin Rush</title>
      <h1 className="text-4xl sm:text-5xl">Report analyzer</h1>
      <p className="mt-3 mb-8 max-w-2xl text-lg text-cream/80">Upload a lab report, check the numbers we read, then see what each nutrition marker means.</p>
      <UploadBox />
      <h2 className="mt-12 text-3xl">Your reports</h2>
      {error ? <div className="mt-5"><LoadError message={error.message} onRetry={retry} /></div> : !data ? <Loader label="Loading reports" /> : data.length === 0 ? <p className="glass mt-5 rounded-card p-6">No reports yet. Your first one will appear here.</p> : (
        <ul className="mt-5 space-y-3">
          {data.map((r) => (
            <li key={r.id}><Link to={`/reports/${r.id}`} className="glass flex items-center justify-between gap-4 rounded-card p-6 hover:bg-cream/15"><span><span className="block font-display text-xl font-semibold">{reportDate(r)}</span><span className={r.checked ? 'text-cream/80' : 'text-saffron'}>{describe(r)}</span></span><ChevronRight aria-hidden="true" className="size-6 shrink-0" /></Link></li>
          ))}
        </ul>
      )}
      {data?.length > 0 && <><h2 className="mt-12 text-3xl">Your progress</h2><Progress /></>}
    </div>
  )
}
