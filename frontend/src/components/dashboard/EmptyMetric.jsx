/** A metric with no data yet. Shows a dash, never an invented number. */
export default function EmptyMetric({ icon: Icon, name, className }) {
  return (
    <div className={`rounded-card p-6 ${className}`}>
      <div className="flex items-center justify-between"><h3 className="text-lg">{name}</h3><Icon aria-hidden="true" className="size-6" /></div>
      <p className="mt-6 font-display text-5xl font-semibold"><span aria-hidden="true">–</span><span className="sr-only">No data</span></p>
      <p className="mt-2 text-sm">Nothing logged yet</p>
    </div>
  )
}
