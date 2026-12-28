import { Check, X } from 'lucide-react'

const does = ['Explains what a nutrition marker means', 'Shows where each food value came from', 'Asks you to confirm anything it is unsure about', 'Respects your diet and allergies']
const never = ['Diagnoses a deficiency or disease', 'Recommends medicine or supplement doses', 'Fills in a missing value with a guess', 'Replaces your doctor or dietitian']

function List({ title, items, icon: Icon, className }) {
  return (
    <div className={`rounded-card p-8 ${className}`}>
      <h3 className="text-2xl">{title}</h3>
      <ul className="mt-5 space-y-4">{items.map((item) => <li key={item} className="flex gap-3"><Icon aria-hidden="true" className="mt-0.5 size-5 shrink-0" strokeWidth={2.5} />{item}</li>)}</ul>
    </div>
  )
}

export default function Trust() {
  return (
    <section className="bg-curry py-20 sm:py-28">
      <div className="container-page grid gap-10 lg:grid-cols-[1fr_1.6fr] lg:items-center">
        <div>
          <h2 className="text-4xl sm:text-5xl">Helpful AI with firm limits</h2>
          <p className="mt-4 text-lg">These are the rules every smart feature follows. The assistant answers from plain rules and the food database, so it works without any AI model.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <List title="It will" items={does} icon={Check} className="bg-leaf text-forest" />
          <List title="It never" items={never} icon={X} className="bg-forest" />
        </div>
      </div>
    </section>
  )
}
