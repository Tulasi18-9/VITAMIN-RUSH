import { AnimatePresence, motion } from 'framer-motion'
import { useState } from 'react'
import { nutrients } from '../../utils/nutrients'

export default function NutrientExplorer() {
  const [selected, setSelected] = useState(nutrients[0])
  return (
    <section id="nutrients" className="bg-turmeric py-20 text-forest sm:py-28">
      <div className="container-page">
        <h2 className="max-w-2xl text-4xl sm:text-5xl">Know what your food does for you</h2>
        <div className="mt-8 flex flex-wrap gap-2" role="group" aria-label="Choose a nutrient">
          {nutrients.map((n) => (
            <button key={n.name} type="button" aria-pressed={n === selected} onClick={() => setSelected(n)} className="min-h-12 rounded-full border-2 border-forest px-5 font-semibold transition-colors hover:bg-saffron aria-pressed:bg-forest aria-pressed:text-cream">{n.name}</button>
          ))}
        </div>
        <div aria-live="polite" className="mt-8 min-h-80">
          <AnimatePresence mode="wait" initial={false}>
            <motion.div key={selected.name} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.2 }} className="grid gap-4 md:grid-cols-2">
              <div className="flex flex-col justify-between gap-8 rounded-card bg-forest p-8 text-cream">
                <h3 className="text-4xl text-turmeric">{selected.name}</h3>
                <p className="text-xl">{selected.role}</p>
              </div>
              <div className="rounded-card bg-cream p-8">
                <h3 className="text-xl">Found in</h3>
                <ul className="mt-4 grid grid-cols-2 gap-2">{selected.foods.map((f) => <li key={f} className="rounded-2xl bg-leaf px-4 py-3 font-medium">{f}</li>)}</ul>
                <p className="mt-6">{selected.tip}</p>
              </div>
            </motion.div>
          </AnimatePresence>
        </div>
        <p className="mt-6 text-sm">General education, not personal advice. Read more in the <a className="font-semibold underline underline-offset-4" href="https://ods.od.nih.gov/factsheets/list-all/" target="_blank" rel="noreferrer">NIH nutrient fact sheets</a>.</p>
      </div>
    </section>
  )
}
