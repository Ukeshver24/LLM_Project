import { useMemo } from 'react'
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import ChartTooltip from './ChartTooltip'
import { CHART, axisProps, robustDomain } from './chartTheme'

// Normalised spectrum (one series, so no legend) with labelled absorption-line markers.
export default function SpectrumChart({ points, lines }) {
  const yDomain = useMemo(() => {
    const [lo, hi] = robustDomain(points.map((p) => p.y), 0.08)
    return [Math.max(0, lo), hi]
  }, [points])

  return (
    <ResponsiveContainer width="100%" height={320}>
      <LineChart data={points} margin={{ top: 24, right: 16, bottom: 28, left: 12 }}>
        <CartesianGrid stroke={CHART.grid} vertical={false} />
        <XAxis
          type="number"
          dataKey="x"
          domain={['dataMin', 'dataMax']}
          tickFormatter={(v) => v.toFixed(0)}
          label={{ value: 'Wavelength (Å)', position: 'insideBottom', offset: -16, fill: CHART.textSecondary, fontSize: 11 }}
          {...axisProps}
        />
        <YAxis
          domain={yDomain}
          allowDataOverflow
          tickFormatter={(v) => v.toFixed(1)}
          width={44}
          label={{ value: 'Relative intensity', angle: -90, position: 'insideLeft', fill: CHART.textSecondary, fontSize: 11, dx: -2 }}
          {...axisProps}
        />
        {lines.map((l) => (
          <ReferenceLine
            key={l.name}
            x={l.wavelength}
            stroke={CHART.textSecondary}
            strokeDasharray="3 3"
            label={{ value: l.name, position: 'top', fill: CHART.textPrimary, fontSize: 11 }}
          />
        ))}
        <Tooltip
          content={<ChartTooltip xLabel="Wavelength (Å)" xDigits={1} yDigits={3} />}
          cursor={{ stroke: CHART.axis }}
          isAnimationActive={false}
        />
        <Line name="Spectrum" dataKey="y" stroke={CHART.primary} strokeWidth={1.25} dot={false} isAnimationActive={false} />
      </LineChart>
    </ResponsiveContainer>
  )
}
