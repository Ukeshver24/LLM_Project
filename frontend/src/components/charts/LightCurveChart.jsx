import { useMemo } from 'react'
import {
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceArea,
  ResponsiveContainer,
  Scatter,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import ChartTooltip from './ChartTooltip'
import { CHART, axisProps, robustDomain } from './chartTheme'

const dot = (props) => <circle cx={props.cx} cy={props.cy} r={1.4} fill={CHART.raw} fillOpacity={0.35} />

// Folded view: raw points (grey), binned median (blue), box model (orange),
// with the transit duration shaded. Full view: raw points only.
export default function LightCurveChart({ points, binned, model, durationHours, folded, xLabel }) {
  const yDomain = useMemo(() => robustDomain(points.map((p) => p.y)), [points])
  const fmtY = (v) => v.toFixed(4)
  // Folded view: round, symmetric hour ticks around mid-transit (0).
  const xTicks = useMemo(() => {
    if (!folded || !points.length) return undefined
    const max = Math.max(...points.map((p) => Math.abs(p.x)))
    const step = [1, 2, 3, 4, 6, 8, 12, 24].find((s) => max / s <= 5) ?? 24
    const n = Math.floor(max / step)
    return Array.from({ length: 2 * n + 1 }, (_, i) => (i - n) * step)
  }, [folded, points])

  return (
    <ResponsiveContainer width="100%" height={320}>
      <ComposedChart margin={{ top: 10, right: 16, bottom: 28, left: 12 }}>
        <CartesianGrid stroke={CHART.grid} strokeDasharray="0" vertical={false} />
        <XAxis
          type="number"
          dataKey="x"
          domain={['dataMin', 'dataMax']}
          ticks={xTicks}
          tickFormatter={(v) => v.toFixed(0)}
          label={{ value: xLabel, position: 'insideBottom', offset: -16, fill: CHART.textSecondary, fontSize: 11 }}
          {...axisProps}
        />
        <YAxis
          type="number"
          dataKey="y"
          domain={yDomain}
          allowDataOverflow
          tickFormatter={fmtY}
          width={62}
          label={{ value: 'Relative flux', angle: -90, position: 'insideLeft', fill: CHART.textSecondary, fontSize: 11, dx: -4 }}
          {...axisProps}
        />
        {folded && durationHours && (
          <ReferenceArea x1={-durationHours / 2} x2={durationHours / 2} fill={CHART.primary} fillOpacity={0.06} />
        )}
        <Tooltip
          content={<ChartTooltip xLabel={folded ? 'Hours from mid-transit' : 'Time (BKJD)'} />}
          cursor={{ stroke: CHART.axis }}
          isAnimationActive={false}
        />
        <Scatter name="Measurements" data={points} shape={dot} isAnimationActive={false} legendType="circle" fill={CHART.raw} />
        {binned?.length > 0 && (
          <Line name="Binned median" data={binned} dataKey="y" stroke={CHART.primary} strokeWidth={2}
            dot={false} isAnimationActive={false} type="linear" />
        )}
        {model?.length > 0 && (
          <Line name="Box model (measured depth)" data={model} dataKey="y" stroke={CHART.secondary}
            strokeWidth={2} strokeDasharray="5 3" dot={false} isAnimationActive={false} type="linear" />
        )}
        {(binned?.length > 0 || model?.length > 0) && (
          <Legend verticalAlign="top" height={24} iconSize={10}
            wrapperStyle={{ fontSize: 11, color: CHART.textSecondary }} />
        )}
      </ComposedChart>
    </ResponsiveContainer>
  )
}
