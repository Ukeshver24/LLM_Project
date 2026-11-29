import { CHART } from './chartTheme'

// Small tooltip showing the x value and each series' y value.
export default function ChartTooltip({ active, payload, xLabel, yLabel, xDigits = 3, yDigits = 5 }) {
  if (!active || !payload?.length) return null
  const x = payload[0].payload.x
  return (
    <div
      className="rounded-md border px-2.5 py-1.5 text-xs shadow-lg"
      style={{ background: CHART.tooltipBg, borderColor: CHART.axis, color: CHART.textPrimary }}
    >
      <p style={{ color: CHART.textSecondary }}>
        {xLabel}: {Number(x).toFixed(xDigits)}
      </p>
      {payload.map((p) => (
        <p key={p.name} className="flex items-center gap-1.5">
          <span className="inline-block size-2 rounded-full" style={{ background: p.color ?? p.fill }} />
          {p.name}: {Number(p.payload.y).toFixed(yDigits)}
          {p.payload.n ? <span style={{ color: CHART.textSecondary }}> ({p.payload.n} pts)</span> : null}
        </p>
      ))}
      {yLabel && <p style={{ color: CHART.textSecondary }}>{yLabel}</p>}
    </div>
  )
}
