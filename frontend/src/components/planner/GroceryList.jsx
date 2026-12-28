import { Trash2 } from 'lucide-react'
import { useState } from 'react'
import Button from '../common/Button'
import Field from '../common/Field'

const detail = (row) => (row.portions === null ? 'Added by you' : `${row.portions === 1 ? '1 portion' : `${row.portions} portions`}${row.grams ? `, about ${row.grams >= 1000 ? `${(row.grams / 1000).toFixed(1)} kg` : `${Math.round(row.grams)} g`}` : ''}`)

export default function GroceryList({ rows, busy, onTick, onAdd, onDelete }) {
  const [name, setName] = useState('')
  const [error, setError] = useState('')
  const sections = [...new Set(rows.map((r) => r.section))]

  async function add(event) {
    event.preventDefault()
    if (!name.trim()) return setError('Type what you want to add')
    const problem = await onAdd(name.trim())
    setError(problem ?? '')
    if (!problem) setName('')
  }
  return (
    <div className="mt-6">
      <p role="status" className="text-cream/80">{rows.filter((r) => r.bought).length} of {rows.length} bought</p>
      <div className="mt-4 columns-1 gap-4 md:columns-2">
        {sections.map((section) => (
          <section key={section} aria-label={section} className="mb-4 break-inside-avoid rounded-card bg-cream p-6 text-forest">
            <h2 className="text-xl">{section}</h2>
            <ul className="mt-2">
              {rows.filter((r) => r.section === section).map((row) => (
                <li key={row.id} className="flex items-center gap-2">
                  <label className="flex min-h-12 flex-1 cursor-pointer items-center gap-3"><input type="checkbox" checked={row.bought} onChange={(e) => onTick(row, e.target.checked)} className="size-5 shrink-0 accent-curry" /><span><span className={row.bought ? 'line-through' : 'font-semibold'}>{row.name}</span><span className="block text-sm">{detail(row)}</span></span></label>
                  {row.portions === null && <button type="button" aria-label={`Remove ${row.name}`} disabled={busy} onClick={() => onDelete(row)} className="grid size-11 place-items-center rounded-full hover:bg-forest/10"><Trash2 aria-hidden="true" className="size-5" /></button>}
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      <form noValidate onSubmit={add} className="max-w-md space-y-4 rounded-card bg-cream p-6 text-forest"><Field label="Add something else" maxLength={80} autoComplete="off" value={name} error={error} onChange={(e) => { setName(e.target.value); setError('') }} /><Button type="submit" variant="dark" disabled={busy}>Add to list</Button></form>
      <p className="mt-4 max-w-2xl text-sm text-cream/80">Portions count the planned meals that use each item, for one person. We give a weight only for food you buy ready to eat. Dishes list their usual main ingredients, so also check oil, salt and spices at home.</p>
    </div>
  )
}
