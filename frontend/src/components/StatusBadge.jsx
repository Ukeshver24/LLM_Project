const STYLE = {
  Extracted: 'bg-emerald-500/15 text-emerald-300',
  Partial: 'bg-amber-500/15 text-amber-300',
  Check: 'bg-rose-500/15 text-rose-300',
}

const HELP = {
  Extracted: 'All six parameters found and valid',
  Partial: 'Some parameters are not in the data',
  Check: 'Some values look wrong; see notes',
}

export default function StatusBadge({ status }) {
  return (
    <span
      title={HELP[status]}
      className={`rounded-full px-2 py-0.5 text-xs font-medium ${STYLE[status] ?? 'bg-space-700 text-slate-300'}`}
    >
      {status}
    </span>
  )
}
