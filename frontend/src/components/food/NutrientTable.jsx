import { formatAmount, inPortion } from '../../utils/foods'

const groups = [['main', 'Energy and main nutrients'], ['vitamin', 'Vitamins'], ['mineral', 'Minerals']]

export default function NutrientTable({ food, grams, meta }) {
  return (
    <div className="grid items-start gap-4 lg:grid-cols-3">
      {groups.map(([group, title]) => (
        <section key={group} aria-label={title} className="glass rounded-card p-6">
          <h3 className="text-xl">{title}</h3>
          <dl className="mt-3 divide-y divide-cream/15">
            {meta.nutrients.filter((n) => n.group === group).map((n) => {
              const amount = inPortion(food, n.id, grams)
              const percent = amount !== null && n.daily_value ? Math.round((amount / n.daily_value) * 100) : null
              return (
                <div key={n.id} className="py-3">
                  <div className="flex justify-between gap-3">
                    <dt>{n.label}{food.fortified.includes(n.id) && <span title="Probably too high for food made in India"> *</span>}</dt>
                    <dd className={amount === null ? 'text-cream/75 italic' : 'font-semibold'}>{formatAmount(amount, n.unit)}{percent !== null && <span className="font-normal text-cream/75"> ({percent}%)</span>}</dd>
                  </div>
                  {percent !== null && <div aria-hidden="true" className="mt-2 h-1.5 rounded-full bg-cream/15"><div className={`h-full rounded-full ${['sodium', 'saturated_fat'].includes(n.id) ? 'bg-cream' : 'bg-turmeric'}`} style={{ width: `${Math.min(percent, 100)}%` }} /></div>}
                </div>
              )
            })}
          </dl>
        </section>
      ))}
    </div>
  )
}
