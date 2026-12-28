import { Check, Plus, TriangleAlert } from 'lucide-react'
import { Link } from 'react-router-dom'
import { MAX_COMPARE, useCompare } from '../../context/CompareContext'
import { costNames, formatAmount, inPortion } from '../../utils/foods'
import FoodImage from './FoodImage'

export function Conflict({ children, className = '' }) {
  return <p className={`flex items-start gap-2 text-sm font-medium text-saffron ${className}`}><TriangleAlert aria-hidden="true" className="mt-0.5 size-4 shrink-0" />{children}</p>
}

/** `sortNutrient` is shown per 100 g because that is what the list is sorted by. */
export default function FoodCard({ food, sortNutrient }) {
  const { picked, toggle } = useCompare()
  const isPicked = picked.some((f) => f.id === food.id)
  const facts = sortNutrient
    ? [[`${sortNutrient.label} per 100 g`, formatAmount(food.per_100g[sortNutrient.id], sortNutrient.unit)]]
    : [['Calories', formatAmount(inPortion(food, 'energy'), 'kcal')], ['Protein', formatAmount(inPortion(food, 'protein'), 'g')]]
  return (
    <li className="glass relative flex flex-col rounded-card p-5 transition-colors hover:bg-cream/12">
      <div className="flex items-start gap-4">
        <FoodImage food={food} className="size-16" />
        <div className="min-w-0 flex-1 pr-11">
          <h3 className="text-xl break-words"><Link to={`/foods/${food.id}`} className="after:absolute after:inset-0 after:rounded-card">{food.name}</Link></h3>
          {food.aliases.length > 0 && <p className="mt-0.5 text-sm text-cream/75">{food.aliases.slice(0, 2).join(', ')}</p>}
        </div>
      </div>
      <dl className="mt-5 flex gap-6">{facts.map(([label, value]) => <div key={label}><dt className="text-sm text-cream/75">{label}</dt><dd className="font-display text-lg font-semibold">{value}</dd></div>)}</dl>
      <p className="mt-2 text-sm text-cream/75">{!sortNutrient && food.serving_label}{!sortNutrient && food.cost_level && ', '}{costNames[food.cost_level]}</p>
      {sortNutrient && food.fortified.includes(sortNutrient.id) && <p className="mt-2 text-sm text-cream/75">Probably too high for India</p>}
      {food.conflict && <Conflict className="mt-3">{food.conflict}</Conflict>}
      <button type="button" aria-pressed={isPicked} aria-label={`Compare ${food.name}`} title="Compare" disabled={!isPicked && picked.length >= MAX_COMPARE} onClick={() => toggle(food)} className="absolute top-4 right-4 z-10 grid size-11 place-items-center rounded-full border border-cream/40 hover:bg-cream/15 disabled:opacity-40 aria-pressed:border-turmeric aria-pressed:bg-turmeric aria-pressed:text-forest">
        {isPicked ? <Check aria-hidden="true" className="size-5" /> : <Plus aria-hidden="true" className="size-5" />}
      </button>
    </li>
  )
}
