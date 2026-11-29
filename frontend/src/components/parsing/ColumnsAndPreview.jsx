import { Search } from 'lucide-react'
import { useMemo, useState } from 'react'

import { formatValue } from '../../utils/format'
import Panel from '../Panel'

const MAX_PREVIEW_COLUMNS = 12

// Searchable column list + preview of the first rows (only the matching columns).
export default function ColumnsAndPreview({ columns, preview }) {
  const [query, setQuery] = useState('')

  const matching = useMemo(() => {
    const q = query.trim().toLowerCase()
    return q ? columns.filter((c) => c.name.toLowerCase().includes(q)) : columns
  }, [columns, query])

  const shown = matching.slice(0, MAX_PREVIEW_COLUMNS)
  const indexes = shown.map((c) => preview.columns.indexOf(c.name))

  return (
    <Panel
      title={`Columns and preview`}
      actions={
        <label className="flex items-center gap-2 rounded-lg border border-space-600 bg-space-800 px-2.5 py-1.5">
          <Search size={14} className="text-slate-500" aria-hidden="true" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search columns"
            aria-label="Search columns"
            className="w-40 bg-transparent text-sm text-slate-200 placeholder:text-slate-500 focus:outline-none"
          />
        </label>
      }
    >
      <p className="mb-3 text-xs text-slate-500">
        {matching.length} of {columns.length} columns
        {matching.length > MAX_PREVIEW_COLUMNS && ` · preview shows the first ${MAX_PREVIEW_COLUMNS}; search to see others`}
      </p>

      <div className="mb-5 max-h-64 overflow-auto rounded-lg border border-space-700">
        <table className="w-full text-left text-xs">
          <thead className="sticky top-0 bg-space-800 text-slate-400">
            <tr>
              <th className="px-3 py-2 font-medium">Column</th>
              <th className="px-3 py-2 font-medium">Type</th>
              <th className="px-3 py-2 font-medium">Unit</th>
              <th className="px-3 py-2 font-medium">Missing</th>
              <th className="px-3 py-2 font-medium">Range</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-space-700/60 text-slate-300">
            {matching.map((c) => (
              <tr key={c.name}>
                <td className="px-3 py-1.5 font-mono">{c.name}</td>
                <td className="px-3 py-1.5">{c.type}</td>
                <td className="px-3 py-1.5">{c.unit ?? '—'}</td>
                <td className="px-3 py-1.5">{c.missing}</td>
                <td className="px-3 py-1.5">
                  {c.min !== undefined ? `${formatValue(c.min)} – ${formatValue(c.max)}` : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3 className="mb-2 text-xs font-semibold text-slate-400">
        First {preview.rows.length} rows
      </h3>
      <div className="overflow-x-auto rounded-lg border border-space-700">
        <table className="w-full text-left text-xs">
          <thead className="bg-space-800 text-slate-400">
            <tr>
              {shown.map((c) => (
                <th key={c.name} className="whitespace-nowrap px-3 py-2 font-mono font-medium">
                  {c.name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-space-700/60 text-slate-300">
            {preview.rows.map((row, r) => (
              <tr key={r}>
                {indexes.map((i, k) => (
                  <td key={k} className="max-w-56 truncate whitespace-nowrap px-3 py-1.5" title={String(row[i] ?? '')}>
                    {formatValue(row[i])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Panel>
  )
}
