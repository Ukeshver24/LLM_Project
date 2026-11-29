import { formatTime } from '../../utils/format'

const LEVEL_STYLE = {
  INFO: 'text-sky-400',
  SUCCESS: 'text-emerald-400',
  WARNING: 'text-amber-400',
  ERROR: 'text-rose-400',
}

// Timestamped messages describing what happened to each upload.
export default function ActivityLog({ entries }) {
  if (!entries.length) {
    return <p className="text-sm text-slate-500">Nothing yet. Upload a file to see its progress here.</p>
  }
  return (
    <ul className="max-h-56 space-y-1 overflow-y-auto font-mono text-xs" aria-live="polite">
      {entries.map((e, i) => (
        <li key={i} className="flex gap-2">
          <span className="text-slate-500">{formatTime(e.time)}</span>
          <span className={`w-16 shrink-0 ${LEVEL_STYLE[e.level] ?? 'text-slate-400'}`}>{e.level}</span>
          <span className="text-slate-300">{e.message}</span>
        </li>
      ))}
    </ul>
  )
}
