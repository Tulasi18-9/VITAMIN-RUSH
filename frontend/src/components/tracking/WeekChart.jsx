import { Bar, BarChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

const ink = 'rgb(251 246 230 / 0.8)'

function Tip({ active, payload }) {
  if (!active || !payload?.length) return null
  const { name, text } = payload[0].payload
  return <div className="rounded-2xl bg-cream px-4 py-2 text-forest shadow-2xl"><p className="font-display text-lg font-semibold">{text}</p><p className="text-sm">{name}</p></div>
}

/** Seven bars. `rows` are { day, name, value, text }; a null value draws no bar, because nothing logged is not zero. */
export default function WeekChart({ title, note, rows, line, colour }) {
  return (
    <figure className="glass min-w-0 rounded-card p-6">
      <figcaption><h3 className="text-xl">{title}</h3><p className="mt-1 text-sm text-cream/80">{note}</p></figcaption>
      <div className="mt-4 h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows} title={title} margin={{ top: 8, right: 4, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} stroke="rgb(251 246 230 / 0.15)" />
            <XAxis dataKey="day" tickLine={false} axisLine={{ stroke: 'rgb(251 246 230 / 0.35)' }} tick={{ fill: ink, fontSize: 13 }} interval={0} />
            <YAxis width={48} tickLine={false} axisLine={false} tick={{ fill: ink, fontSize: 13 }} tickFormatter={(v) => v.toLocaleString('en-IN')} />
            <Tooltip content={<Tip />} cursor={{ fill: 'rgb(251 246 230 / 0.08)', stroke: 'none' }} isAnimationActive={false} />
            <Bar dataKey="value" fill={colour} maxBarSize={24} radius={[4, 4, 0, 0]} isAnimationActive={false} />
            {line && <ReferenceLine y={line} stroke={ink} strokeWidth={1.5} strokeDasharray="6 4" ifOverflow="extendDomain" />}
          </BarChart>
        </ResponsiveContainer>
      </div>
    </figure>
  )
}
