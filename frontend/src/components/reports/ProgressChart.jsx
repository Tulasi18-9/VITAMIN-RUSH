import { CartesianGrid, Line, LineChart, ReferenceArea, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { chartScale, formatRange, sharedRange } from '../../utils/reports'
import { formatDay } from '../../utils/week'

const ink = 'rgb(251 246 230 / 0.8)'
const shortDate = (time) => new Date(time).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: '2-digit' })

function Tip({ active, payload, unit }) {
  if (!active || !payload?.length) return null
  const point = payload[0].payload
  return <div className="rounded-2xl bg-cream px-4 py-2 text-forest shadow-2xl"><p className="font-display text-lg font-semibold">{point.value} {unit}</p><p className="text-sm">{formatDay(point.date, { day: 'numeric', month: 'long', year: 'numeric' })}</p><p className="text-sm">Range: {formatRange({ ...point, unit })}</p></div>
}

/** One test over time. Dates are spaced by real time, and the shaded band is the printed range when every report has the same one. */
export default function ProgressChart({ series }) {
  const rows = series.points.map((p) => ({ ...p, time: new Date(`${p.date}T00:00`).getTime() }))
  const range = sharedRange(series.points)
  const { ticks, domain, shade } = chartScale(series.points, range)
  return (
    <div className="mt-4 h-72">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={rows} title={`${series.label} over time`} margin={{ top: 12, right: 28, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke="rgb(251 246 230 / 0.15)" />
          <XAxis dataKey="time" type="number" scale="time" domain={['dataMin', 'dataMax']} ticks={[...new Set(rows.map((r) => r.time))]} padding={{ left: 28, right: 12 }} minTickGap={16} interval="preserveStartEnd" tickFormatter={shortDate} tickLine={false} axisLine={{ stroke: 'rgb(251 246 230 / 0.35)' }} tick={{ fill: ink, fontSize: 13 }} />
          <YAxis width={52} domain={domain} ticks={ticks} interval={0} tickLine={false} axisLine={false} tick={{ fill: ink, fontSize: 13 }} tickFormatter={(v) => v.toLocaleString('en-IN')} />
          {shade && <ReferenceArea y1={shade[0]} y2={shade[1]} fill="var(--color-cream)" fillOpacity={0.09} />}
          {range && [range.ref_low, range.ref_high].filter((v) => v !== null).map((v) => <ReferenceLine key={v} y={v} stroke={ink} strokeWidth={1.5} strokeDasharray="6 4" />)}
          <Tooltip content={<Tip unit={series.unit} />} cursor={{ stroke: 'rgb(251 246 230 / 0.4)' }} isAnimationActive={false} />
          <Line dataKey="value" type="linear" stroke="var(--color-turmeric)" strokeWidth={2} dot={{ r: 5, fill: 'var(--color-turmeric)', stroke: 'var(--color-forest)', strokeWidth: 2 }} activeDot={{ r: 7, fill: 'var(--color-turmeric)', stroke: 'var(--color-cream)', strokeWidth: 2 }} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
