import { ArrowLeft } from 'lucide-react'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import Button from '../components/common/Button'
import LoadError from '../components/common/LoadError'
import Loader from '../components/common/Loader'
import CheckForm from '../components/reports/CheckForm'
import DeleteReport from '../components/reports/DeleteReport'
import ResultCard from '../components/reports/ResultCard'
import WhatToEat from '../components/reports/WhatToEat'
import useRequest from '../hooks/useRequest'
import { getLabTests, getReport } from '../services/reports'
import { reportDate } from '../utils/reports'

function Report({ loaded, tests }) {
  const [report, setReport] = useState(loaded)
  const [editing, setEditing] = useState(!loaded.checked)
  const saved = (next) => { setReport(next); setEditing(false); window.scrollTo({ top: 0 }) }
  return (
    <>
      <h1 className="mt-6 text-4xl sm:text-5xl">{editing ? 'Check the numbers' : 'Your results'}</h1>
      <p className="mt-3 max-w-2xl text-lg text-cream/80">
        {!editing ? reportDate(report) : <>Compare each one with your report and fix anything we got wrong.{report.read_by === 'ocr' && ' We read this from a picture, so look closely at decimal points.'} We explain the results after that.</>}
      </p>
      {editing ? <CheckForm report={report} tests={tests} onSaved={saved} onCancel={report.checked ? () => setEditing(false) : undefined} /> : (
        <>
          <ul className="mt-8 grid gap-4 md:grid-cols-2">{report.results.map((r) => <ResultCard key={r.test} result={r} />)}</ul>
          <WhatToEat reportId={report.id} />
          <ul className="mt-8 max-w-3xl space-y-2 rounded-card bg-curry p-7">{report.notes.map((n) => <li key={n}>{n}</li>)}</ul>
        </>
      )}
      <div className="mt-10 flex flex-wrap gap-3 border-t border-cream/15 pt-8">{!editing && <Button onClick={() => setEditing(true)}>Change the numbers</Button>}<DeleteReport id={report.id} /></div>
    </>
  )
}

export default function ReportPage() {
  const { id } = useParams()
  const { data, error, loading, retry } = useRequest(id, (signal) => getReport(id, signal))
  const tests = useRequest('lab-tests', getLabTests)
  return (
    <div className="mx-auto max-w-5xl">
      <title>Report | Vitamin Rush</title>
      <Link to="/reports" className="inline-flex min-h-11 items-center gap-2 font-medium underline-offset-4 hover:underline"><ArrowLeft aria-hidden="true" className="size-5" />All reports</Link>
      {error || tests.error ? <div className="mt-6"><LoadError message={(error ?? tests.error).message} onRetry={() => { retry(); tests.retry() }} /></div> : loading || !data || !tests.data ? <Loader label="Loading report" /> : <Report key={data.id} loaded={data} tests={tests.data} />}
    </div>
  )
}
