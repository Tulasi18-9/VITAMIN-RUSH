import { formatRange } from '../../utils/foods'

/** The person's daily guide, or what is still needed to work it out. */
export default function GuideCard({ guide, note }) {
  const rows = guide && [
    ['Calories', formatRange(guide)], ['Protein', `about ${guide.protein} g`], ['Calcium', `${guide.calcium.toLocaleString('en-IN')} mg`],
    ...(guide.iron ? [['Iron', `${guide.iron} mg`]] : []),
  ]
  return (
    <section aria-labelledby="daily-guide" className="mt-8 rounded-card bg-curry p-6 sm:p-8">
      <h2 id="daily-guide" className="text-2xl">Your daily guide</h2>
      {rows && <dl className="mt-4 grid grid-cols-2 gap-5 sm:grid-cols-4">{rows.map(([name, value]) => <div key={name}><dt className="text-sm">{name}</dt><dd className="font-display text-xl font-semibold">{value}</dd></div>)}</dl>}
      <p className={rows ? 'mt-4 text-sm' : 'mt-3'}>{note}</p>
      {rows && <p className="mt-2 text-sm">Protein, calcium and iron are <a href="https://www.nin.res.in/rdabook/brief_note.pdf" target="_blank" rel="noreferrer" className="font-semibold underline underline-offset-4">India&apos;s recommended amounts (ICMR-NIN 2020)</a>. Your meal planner uses the calorie range to size portions.</p>}
    </section>
  )
}
