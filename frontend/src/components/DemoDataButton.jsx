import { Sparkles } from 'lucide-react'
import { useState } from 'react'

import { loadDemoData } from '../api/client'

// Adds the bundled real NASA Kepler files to the uploads with one click.
export default function DemoDataButton({ onDone, onError }) {
  const [busy, setBusy] = useState(false)

  const handleClick = async () => {
    setBusy(true)
    try {
      onDone?.(await loadDemoData())
    } catch (err) {
      onError?.(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={busy}
      className="flex items-center gap-2 rounded-lg border border-space-600 px-3 py-2 text-sm text-slate-200 hover:bg-space-800 disabled:opacity-50"
    >
      <Sparkles size={15} className="text-accent-400" aria-hidden="true" />
      {busy ? 'Loading…' : 'Load demo data (Kepler, NASA)'}
    </button>
  )
}
