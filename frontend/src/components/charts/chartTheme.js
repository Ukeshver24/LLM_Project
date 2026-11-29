// Chart colours for the dark theme. Validated with the dataviz palette checker
// against the chart surface #0c1222 (contrast, colour-blind separation: all pass).
export const CHART = {
  primary: '#338ced', // main data line (binned light curve, spectrum)
  secondary: '#e76624', // model / second series
  raw: '#9c9c9c', // raw measurements (neutral, kept in the background)
  grid: '#303030',
  axis: '#474747',
  textPrimary: '#efefef',
  textSecondary: '#9c9c9c',
  tooltipBg: '#131b2e',
}

export const axisProps = {
  stroke: CHART.axis,
  tick: { fill: CHART.textSecondary, fontSize: 11 },
  tickLine: { stroke: CHART.axis },
}

// Robust y-range: ignore the most extreme 1% of points on each side, then pad.
export function robustDomain(values, pad = 0.15) {
  const sorted = values.filter(Number.isFinite).sort((a, b) => a - b)
  if (!sorted.length) return ['auto', 'auto']
  const lo = sorted[Math.floor(sorted.length * 0.01)]
  const hi = sorted[Math.ceil(sorted.length * 0.99) - 1]
  const span = hi - lo || Math.abs(hi) * 0.01 || 1
  return [lo - span * pad, hi + span * pad]
}

// Download chart data as CSV (the "Export" action for plots).
export function downloadCsv(filename, header, rows) {
  const text = [header.join(','), ...rows.map((r) => r.join(','))].join('\n')
  const url = URL.createObjectURL(new Blob([text], { type: 'text/csv' }))
  const a = Object.assign(document.createElement('a'), { href: url, download: filename })
  a.click()
  URL.revokeObjectURL(url)
}
