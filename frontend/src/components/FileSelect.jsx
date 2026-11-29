import { Link } from 'react-router'

// Dropdown for choosing one uploaded file. Shows a hint when nothing is uploaded.
export default function FileSelect({ files, value, onChange, filter }) {
  const options = filter ? files.filter(filter) : files

  if (!options.length) {
    return (
      <p className="text-sm text-slate-400">
        No suitable files uploaded yet.{' '}
        <Link to="/ingestion" className="text-accent-400 hover:underline">
          Upload a file first
        </Link>
        .
      </p>
    )
  }

  return (
    <label className="flex flex-wrap items-center gap-3 text-sm">
      <span className="text-slate-400">File</span>
      <select
        value={value ?? ''}
        onChange={(e) => onChange(e.target.value)}
        className="min-w-64 flex-1 rounded-lg border border-space-600 bg-space-800 px-3 py-2 text-slate-200 focus:border-accent-500 focus:outline-none"
      >
        {options.map((f) => (
          <option key={f.id} value={f.id}>
            {f.original_name} ({f.kind === 'fits' ? 'FITS' : 'table'})
          </option>
        ))}
      </select>
    </label>
  )
}
