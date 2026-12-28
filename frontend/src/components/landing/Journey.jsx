import { ArrowRight } from 'lucide-react'
import Reveal from '../common/Reveal'

const art = {
  report: <><rect x="50" y="14" width="100" height="132" rx="12" fill="var(--color-cream)" /><path d="M66 40h44M66 54h28" stroke="var(--color-forest)" strokeWidth="6" strokeLinecap="round" />{[78, 100, 122].map((y, i) => <g key={y}><path d={`M66 ${y}h68`} stroke="var(--color-leaf)" strokeWidth="8" strokeLinecap="round" /><circle cx={[88, 116, 102][i]} cy={y} r="8" fill="var(--color-curry)" /></g>)}</>,
  match: <><circle cx="100" cy="80" r="26" fill="var(--color-forest)" />{[0, 72, 144, 216, 288].map((a, i) => <g key={a} transform={`rotate(${a} 100 80)`}><path d="M100 54V30" stroke="var(--color-forest)" strokeWidth="4" /><circle cx="100" cy="22" r="15" fill={i % 2 ? 'var(--color-curry)' : 'var(--color-cream)'} /></g>)}<path d="M88 80l9 9 16-18" fill="none" stroke="var(--color-turmeric)" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" /></>,
  plate: <><circle cx="100" cy="80" r="66" fill="var(--color-cream)" /><circle cx="100" cy="80" r="50" fill="none" stroke="var(--color-forest)" strokeOpacity=".2" strokeWidth="3" /><path d="M100 80V32a48 48 0 0 1 42 72z" fill="var(--color-turmeric)" /><path d="M100 80l42 24a48 48 0 0 1-84 0z" fill="var(--color-curry)" /><path d="M100 80L58 104a48 48 0 0 1 42-72z" fill="var(--color-leaf)" /></>,
}

const steps = [
  ['report', 'bg-leaf', 'Read your report', 'Upload a lab report. Values, units and the printed reference ranges are pulled out for you to check.'],
  ['match', 'bg-turmeric', 'Find the right foods', 'Nutrients are matched to foods that fit your diet, allergies and budget.'],
  ['plate', 'bg-saffron', 'Fill your plate', 'Turn those foods into a weekly plan and a grocery list you can really use.'],
]

export default function Journey() {
  return (
    <section id="how-it-works" className="bg-cream py-20 text-forest sm:py-28">
      <div className="container-page">
        <h2 className="max-w-2xl text-4xl sm:text-5xl">A page of numbers becomes dinner</h2>
        <ol className="mt-12 grid gap-5 md:grid-cols-3">
          {steps.map(([id, colour, title, text], i) => (
            <li key={id} className="relative">
              <Reveal delay={i * 0.1} className={`h-full rounded-card p-7 ${colour}`}>
                <svg viewBox="0 0 200 160" className="mx-auto h-44 w-full" aria-hidden="true">{art[id]}</svg>
                <h3 className="mt-6 text-2xl">{title}</h3>
                <p className="mt-2">{text}</p>
              </Reveal>
              {i < 2 && <ArrowRight aria-hidden="true" className="absolute top-1/3 -right-8 z-10 hidden size-11 rounded-full bg-forest p-2.5 text-cream md:block" />}
            </li>
          ))}
        </ol>
      </div>
    </section>
  )
}
