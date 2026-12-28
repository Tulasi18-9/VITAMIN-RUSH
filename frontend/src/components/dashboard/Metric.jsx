/** One number from today's log. With nothing logged it shows a dash, never an invented number. */
export default function Metric({ icon: Icon, name, value, note, className }) {
  return (
    <div className={`rounded-card p-6 ${className}`}>
      <div className="flex items-center justify-between"><h2 className="text-lg">{name}</h2><Icon aria-hidden="true" className="size-6" /></div>
      <p className="mt-6 font-display text-4xl font-semibold">{value ?? <><span aria-hidden="true">–</span><span className="sr-only">No data</span></>}</p>
      <p className="mt-2 text-sm">{value ? note : 'Nothing logged yet'}</p>
    </div>
  )
}
