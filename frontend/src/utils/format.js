export function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

// Show numbers compactly (max 6 significant digits) and missing values as "—".
export function formatValue(value) {
  if (value === null || value === undefined || value === '') return '—'
  if (typeof value === 'number') {
    if (Number.isInteger(value)) return String(value)
    const abs = Math.abs(value)
    if (abs !== 0 && (abs < 1e-4 || abs >= 1e7)) return value.toExponential(3)
    return String(Number(value.toPrecision(6)))
  }
  if (typeof value === 'boolean') return value ? 'true' : 'false'
  return String(value)
}

export function formatTime(value) {
  return new Date(value).toLocaleTimeString([], { hour12: false })
}

export function formatDateTime(value) {
  return new Date(value).toLocaleString([], {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
}
