import { lazy, Suspense, useState } from 'react'
import { Link } from 'react-router-dom'
import useRequest from '../../hooks/useRequest'
import { getProgress } from '../../services/reports'
import { describeChange, formatRange, sharedRange, statuses } from '../../utils/reports'
import { formatDay } from '../../utils/week'
import LoadError from '../common/LoadError'
import Loader from '../common/Loader'

const ProgressChart = lazy(() => import('./ProgressChart'))
const longDate = (iso) => formatDay(iso, { day: 'numeric', month: 'long', year: 'numeric' })
const idOf = (s) => `${s.test} ${s.unit ?? ''}`
const count = (n) => (n === 1 ? '1 report is' : `${n} reports are`)

function Series({ series }) {
  const range = sharedRange(series.points)
  const printed = series.points.some((p) => p.ref_low !== null || p.ref_high !== null)
  return (
    <section aria-label={`${series.label} over time`} className="glass mt-3 min-w-0 rounded-card p-6">
      <h3 className="text-xl">{series.label}{series.unit && `, in ${series.unit}`}</h3>
      <p className="mt-2">{describeChange(series, longDate)}</p>
      <p className="mt-1 text-sm text-cream/80">{range ? `Shaded area: the range printed on your reports, ${formatRange({ ...range, unit: series.unit }).replace('Up', 'up')}.` : printed ? 'The printed range is not the same on every report, so it is listed below and not drawn.' : 'No range was printed on these reports.'}</p>
      <Suspense fallback={<Loader label="Drawing your chart" />}><ProgressChart series={series} /></Suspense>
      <div className="mt-4 overflow-x-auto">
        <table className="w-full text-left text-sm">
          <caption className="sr-only">{series.label} on each report</caption>
          <thead><tr><th scope="col" className="py-2 pr-4">Date</th><th scope="col" className="py-2 pr-4">Result</th><th scope="col" className="py-2 pr-4">Printed range</th><th scope="col" className="py-2">Compared with it</th></tr></thead>
          <tbody>{[...series.points].reverse().map((p) => <tr key={p.report_id} className="border-t border-cream/15"><th scope="row" className="py-1 pr-4 font-medium"><Link to={`/reports/${p.report_id}`} className="inline-flex min-h-11 items-center underline underline-offset-4">{longDate(p.date)}</Link></th><td className="py-1 pr-4 whitespace-nowrap">{p.value} {series.unit}</td><td className="py-1 pr-4">{formatRange({ ...p, unit: null })}</td><td className="py-1">{statuses[p.status][0]}</td></tr>)}</tbody>
        </table>
      </div>
    </section>
  )
}

/** How each test changed between reports. Mount it again after reports change. */
export default function Progress() {
  const { data, error, retry } = useRequest('progress', getProgress)
  const [picked, setPicked] = useState(null)
  if (error) return <div className="mt-5"><LoadError message={error.message} onRetry={retry} /></div>
  if (!data) return <Loader label="Loading your progress" />
  const series = data.series.find((s) => idOf(s) === picked) ?? data.series[0]
  const leftOut = [data.unchecked && `${count(data.unchecked)} waiting for you to check the numbers.`, data.undated && `${count(data.undated)} missing a date. Open it and choose "Change the numbers" to add one.`].filter(Boolean).join(' ')
  return (
    <>
      {!series ? <p className="glass mt-5 rounded-card p-6">A chart appears here once the same test, in the same unit, is on two of your checked reports with different dates.</p> : (
        <>
          <div role="group" aria-label="Test in the chart" className="mt-5 flex gap-2 overflow-x-auto pb-2">{data.series.map((s) => <button key={idOf(s)} type="button" aria-pressed={s === series} onClick={() => setPicked(idOf(s))} className="min-h-11 shrink-0 rounded-full border border-cream/35 px-5 font-medium hover:bg-cream/10 aria-pressed:border-turmeric aria-pressed:bg-turmeric aria-pressed:text-forest">{s.label}{data.series.filter((o) => o.test === s.test).length > 1 && ` (${s.unit ?? 'no unit'})`}</button>)}</div>
          <Series key={idOf(series)} series={series} />
          <p className="mt-4 max-w-3xl text-sm text-cream/80">A higher or lower number is not better or worse by itself. Results move a little from day to day, and labs can measure differently. Ask your doctor what a change means for you.</p>
        </>
      )}
      {leftOut && <p className="mt-3 max-w-3xl text-sm text-saffron">Not in the chart: {leftOut}</p>}
    </>
  )
}
