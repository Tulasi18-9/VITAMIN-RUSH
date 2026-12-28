import { useState } from 'react'
import { commonAllergies } from '../../utils/profileOptions'
import ChoiceGroup from '../common/ChoiceGroup'
import Field from '../common/Field'

export default function AllergyPicker({ value, onChange, error }) {
  const [draft, setDraft] = useState('')
  const [draftError, setDraftError] = useState('')
  const known = commonAllergies.map(([id]) => id)
  const options = [...commonAllergies, ...value.filter((v) => !known.includes(v)).map((v) => [v, v[0].toUpperCase() + v.slice(1)])]

  function add() {
    const name = draft.trim().replace(/\s+/g, ' ').toLowerCase()
    if (name.length < 2 || name.length > 40) return setDraftError('Use 2 to 40 characters')
    const match = commonAllergies.find(([id, label]) => id === name || label.toLowerCase() === name)?.[0] ?? name
    if (!value.includes(match)) onChange([...value, match])
    setDraft('')
    setDraftError('')
  }

  return (
    <div className="space-y-5">
      <ChoiceGroup legend="Allergies" hint="Pick everything you must avoid. Select again to remove it." name="allergies" multiple options={options} value={value} onChange={onChange} error={error} />
      <div className="flex max-w-md items-start gap-2">
        <div className="flex-1"><Field label="Add another allergy" value={draft} error={draftError} maxLength={60} onChange={(e) => { setDraft(e.target.value); setDraftError('') }} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); add() } }} /></div>
        <button type="button" onClick={add} className="mt-[1.875rem] min-h-12 rounded-2xl border-2 border-forest px-5 font-semibold hover:bg-saffron">Add</button>
      </div>
    </div>
  )
}
