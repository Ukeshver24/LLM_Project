import { FileSpreadsheet, FileImage, Trash2 } from 'lucide-react'

import { formatBytes, formatDateTime } from '../../utils/format'

export default function FileList({ files, onDelete, busyId }) {
  if (!files.length) {
    return <p className="text-sm text-slate-500">No files uploaded yet.</p>
  }
  return (
    <ul className="divide-y divide-space-700">
      {files.map((f) => {
        const Icon = f.kind === 'fits' ? FileImage : FileSpreadsheet
        return (
          <li key={f.id} className="flex items-center gap-3 py-3">
            <Icon size={18} className="shrink-0 text-accent-400" aria-hidden="true" />
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm text-slate-200" title={f.original_name}>
                {f.original_name}
              </p>
              <p className="text-xs text-slate-500">
                {f.kind === 'fits' ? 'FITS' : 'Table'} · {formatBytes(f.size_bytes)} ·{' '}
                {formatDateTime(f.uploaded_at)}
              </p>
            </div>
            <button
              type="button"
              onClick={() => onDelete(f)}
              disabled={busyId === f.id}
              aria-label={`Delete ${f.original_name}`}
              className="rounded-md p-2 text-slate-500 hover:bg-space-800 hover:text-rose-400 disabled:opacity-40"
            >
              <Trash2 size={16} aria-hidden="true" />
            </button>
          </li>
        )
      })}
    </ul>
  )
}
