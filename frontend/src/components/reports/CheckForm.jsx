import { Trash2 } from 'lucide-react'
import { useId, useState } from 'react'
import { saveReport } from '../../services/reports'
import { reportDate } from '../../utils/reports'
import Button from '../common/Button'
import Field from '../common/Field'

const selectClass = 'min-h-12 w-full rounded-2xl border-2 border-forest/60 bg-white px-4 text-base text-forest'
const isNumber = (text) => /^\d+(\.\d+)?$/.test(text)
const show = (value) => (value === null || value === undefined ? '' : String(value))
const toRow = (r) => ({ ...r, value: show(r.value), ref_low: show(r.ref_low), ref_high: show(r.ref_high), unit: r.unit ?? '' })

function check(row) {
  const errors = {}
  if (!isNumber(row.value)) errors.value = 'Enter the number from your report'
  for (const key of ['ref_low', 'ref_high']) if (row[key] && !isNumber(row[key])) errors[key] = 'Enter a number or leave it empty'
  if (!errors.ref_low && !errors.ref_high && row.ref_low && row.ref_high && Number(row.ref_low) >= Number(row.ref_high)) errors.ref_high = 'This must be higher than the start'
  return errors
}

function UnitSelect({ units, value, onChange }) {
  const id = useId()
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block font-semibold">Unit</label>
      <select id={id} value={value} onChange={onChange} className={selectClass}><option value="">Not printed</option>{units.map((u) => <option key={u}>{u}</option>)}</select>
    </div>
  )
}

/** The person compares every number with their own report before anything is explained. */
export default function CheckForm({ report, tests, onSaved, onCancel }) {
  const [rows, setRows] = useState(() => report.results.map(toRow))
  const [day, setDay] = useState(report.collected_on ?? '')
  const [showErrors, setShowErrors] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const id = useId()
  const missing = tests.filter((t) => !rows.some((r) => r.test === t.id))
  const change = (test, key) => (e) => setRows(rows.map((r) => (r.test === test ? { ...r, [key]: e.target.value } : r)))

  async function submit(event) {
    event.preventDefault()
    setShowErrors(true)
    setError('')
    if (!rows.length) return setError('Keep at least one result, or delete the report.')
    if (rows.some((r) => Object.keys(check(r)).length)) return setError('Some numbers need fixing. They are marked above.')
    setBusy(true)
    const number = (text) => (text ? Number(text) : null)
    try {
      onSaved(await saveReport(report.id, {
        collected_on: day || null,
        results: rows.map((r) => ({ test: r.test, value: Number(r.value), unit: r.unit || null, ref_low: number(r.ref_low), ref_high: number(r.ref_high) })),
      }))
    } catch (e) {
      setError([e.message, ...(e.details ?? []).map((d) => d.message)].join(' '))
      setBusy(false)
    }
  }

  return (
    <form noValidate onSubmit={submit} className="mt-8 space-y-4">
      <div className="max-w-xs rounded-card bg-cream p-6 text-forest"><Field label="Date on the report" type="date" min="1950-01-01" value={day} onChange={(e) => setDay(e.target.value)} hint={day ? `That is ${reportDate({ collected_on: day })}` : 'Leave it empty if there is none'} /></div>
      {rows.map((row) => {
        const errors = showErrors ? check(row) : {}
        return (
          <fieldset key={row.test} className="rounded-card bg-cream p-6 text-forest">
            <legend className="sr-only">{row.label}</legend>
            <div className="flex items-start justify-between gap-4">
              <div>
                <p aria-hidden="true" className="font-display text-xl font-semibold">{row.label}</p>
                {row.source_line && <p className="mt-1 text-sm wrap-anywhere">We read: "{row.source_line}"</p>}
                {row.unclear && <p className="mt-2 w-fit rounded-full bg-turmeric px-3 py-1 text-sm font-semibold">Look closely, this line was not clear</p>}
              </div>
              <button type="button" aria-label={`Remove ${row.label}`} onClick={() => setRows(rows.filter((r) => r !== row))} className="grid size-11 shrink-0 place-items-center rounded-full hover:bg-forest/10"><Trash2 aria-hidden="true" className="size-5" /></button>
            </div>
            <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Field label="Result" inputMode="decimal" autoComplete="off" maxLength={12} value={row.value} error={errors.value} onChange={change(row.test, 'value')} />
              <UnitSelect units={tests.find((t) => t.id === row.test).units} value={row.unit} onChange={change(row.test, 'unit')} />
              <Field label="Range starts at" inputMode="decimal" autoComplete="off" maxLength={12} value={row.ref_low} error={errors.ref_low} onChange={change(row.test, 'ref_low')} />
              <Field label="Range ends at" inputMode="decimal" autoComplete="off" maxLength={12} value={row.ref_high} error={errors.ref_high} onChange={change(row.test, 'ref_high')} />
            </div>
          </fieldset>
        )
      })}
      {missing.length > 0 && (
        <div className="glass max-w-md rounded-card p-6">
          <label htmlFor={id} className="mb-1.5 block font-semibold">Add a result we missed</label>
          <select id={id} value="" onChange={(e) => { const test = tests.find((t) => t.id === e.target.value); setRows([...rows, toRow({ test: test.id, label: test.label, source_line: null, unclear: false })]) }} className={selectClass}>
            <option value="">Choose a test</option>{missing.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
          </select>
        </div>
      )}
      {error && <p role="alert" className="rounded-3xl border border-saffron/60 p-5 text-saffron">{error}</p>}
      <p className="pt-2 text-lg">Do all the numbers match your report? Next you will see what they mean and what to eat.</p>
      <div className="flex flex-wrap gap-3">
        <Button type="submit" disabled={busy} className="disabled:opacity-60">{busy ? 'Saving' : 'Save and show my foods'}</Button>
        {onCancel && <Button variant="outline" onClick={onCancel}>Cancel</Button>}
      </div>
    </form>
  )
}
