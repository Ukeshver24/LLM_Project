// One small labelled number (used in summary rows).
export default function Stat({ label, value, hint }) {
  return (
    <div className="rounded-xl border border-space-700 bg-space-900/80 px-4 py-3">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="mt-1 text-lg font-semibold text-slate-100">{value}</p>
      {hint && <p className="text-xs text-slate-500">{hint}</p>}
    </div>
  )
}
