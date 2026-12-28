import { useId, useState } from 'react'

export default function Portion({ food, grams, setGrams }) {
  const id = useId()
  const [text, setText] = useState(String(grams))
  const change = (value) => { setText(value); const n = Number(value); if (n > 0 && n <= 2000) setGrams(n) }
  const valid = Number(text) > 0 && Number(text) <= 2000
  return (
    <div className="flex flex-wrap items-end gap-3">
      <div><label htmlFor={id} className="mb-1.5 block font-semibold">Portion in grams</label><input id={id} type="number" min="1" max="2000" value={text} aria-invalid={!valid} onChange={(e) => change(e.target.value)} className="min-h-12 w-32 rounded-2xl bg-cream px-4 text-base text-forest" /></div>
      <button type="button" onClick={() => change(String(food.serving_grams))} className="min-h-12 rounded-full border border-cream/40 px-5 font-medium hover:bg-cream/10">{food.serving_label === `${food.serving_grams} g` ? food.serving_label : `${food.serving_label} (${food.serving_grams} g)`}</button>
      {food.serving_grams !== 100 && <button type="button" onClick={() => change('100')} className="min-h-12 rounded-full border border-cream/40 px-5 font-medium hover:bg-cream/10">100 g</button>}
      {!valid && <p role="alert" className="w-full text-saffron">Enter 1 to 2000 grams. Showing {grams} g.</p>}
    </div>
  )
}
