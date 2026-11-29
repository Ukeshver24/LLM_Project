import { UploadCloud } from 'lucide-react'
import { useState } from 'react'

// A click-or-drop area for choosing one file.
export default function FilePicker({ accept, hint, disabled, onSelect }) {
  const [dragging, setDragging] = useState(false)

  const handleDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    if (disabled) return
    const file = e.dataTransfer.files?.[0]
    if (file) onSelect(file)
  }

  return (
    <label
      onDragOver={(e) => {
        e.preventDefault()
        if (!disabled) setDragging(true)
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      className={`flex cursor-pointer flex-col items-center gap-2 rounded-xl border-2 border-dashed px-6 py-10 text-center transition-colors focus-within:border-accent-500 ${
        dragging
          ? 'border-accent-500 bg-accent-500/10'
          : 'border-space-600 hover:border-space-600 hover:bg-space-800/50'
      } ${disabled ? 'pointer-events-none opacity-50' : ''}`}
    >
      <UploadCloud size={32} className="text-accent-400" aria-hidden="true" />
      <span className="text-sm text-slate-200">
        Drop a file here, or <span className="text-accent-400 underline">choose a file</span>
      </span>
      <span className="text-xs text-slate-500">{hint}</span>
      <input
        type="file"
        accept={accept}
        disabled={disabled}
        className="sr-only"
        onChange={(e) => {
          const file = e.target.files?.[0]
          if (file) onSelect(file)
          e.target.value = '' // allow choosing the same file again
        }}
      />
    </label>
  )
}
