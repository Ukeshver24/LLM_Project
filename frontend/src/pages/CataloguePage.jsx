import { ChevronDown, ChevronRight, Download, Loader, Search } from 'lucide-react'
import { Fragment, useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router'

import { CATALOGUE_CSV_URL, getCatalogue } from '../api/client'
import DemoDataButton from '../components/DemoDataButton'
import PageHeader from '../components/PageHeader'
import Panel from '../components/Panel'
import StatusBadge from '../components/StatusBadge'
import { formatValue } from '../utils/format'

const COLUMNS = [
  { key: 'object_id', label: 'Star' },
  { key: 'ra_deg', label: 'RA (J2000)', show: (s) => s.ra_hms },
  { key: 'dec_deg', label: 'Dec (J2000)', show: (s) => s.dec_dms },
  {
    key: 'magnitude',
    label: 'Apparent mag',
    show: (s) => (s.magnitude == null ? null : `${formatValue(s.magnitude)} (${s.magnitude_band})`),
  },
  { key: 'spectral_type', label: 'Spectral type' },
  { key: 'teff_k', label: 'Teff (K)', show: (s) => (s.teff_k == null ? null : Math.round(s.teff_k)) },
  { key: 'status', label: 'Status' },
]

const STATUSES = ['All', 'Extracted', 'Partial', 'Check']

export default function CataloguePage({ step }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [query, setQuery] = useState('')
  const [status, setStatus] = useState('All')
  const [sort, setSort] = useState({ key: 'object_id', dir: 1 })
  const [open, setOpen] = useState(null)

  const load = useCallback(async () => {
    try {
      setData(await getCatalogue())
      setError(null)
    } catch (err) {
      setError(err.message)
    }
  }, [])

  useEffect(() => {
    const t = setTimeout(load, 0)
    return () => clearTimeout(t)
  }, [load])

  const rows = useMemo(() => {
    if (!data) return []
    const q = query.trim().toLowerCase()
    return data.stars
      .filter((s) => status === 'All' || s.status === status)
      .filter((s) => !q || [s.object_id, ...s.aliases].some((n) => n.toLowerCase().includes(q)))
      .sort((a, b) => {
        const x = a[sort.key]
        const y = b[sort.key]
        if (x == null && y == null) return 0
        if (x == null) return 1 // missing values always last
        if (y == null) return -1
        return (x > y ? 1 : x < y ? -1 : 0) * sort.dir
      })
  }, [data, query, status, sort])

  const toggleSort = (key) =>
    setSort((s) => (s.key === key ? { key, dir: -s.dir } : { key, dir: 1 }))

  return (
    <>
      <PageHeader step={step.number} title="Star catalogue" description={step.description} />

      {error && (
        <Panel>
          <p className="text-sm text-rose-400">{error}</p>
        </Panel>
      )}
      {!data && !error && (
        <p className="flex items-center gap-2 text-sm text-slate-400">
          <Loader size={16} className="animate-spin" aria-hidden="true" /> Extracting parameters…
        </p>
      )}

      {data && data.stars.length === 0 && (
        <Panel>
          <div className="flex flex-col items-start gap-3">
            <p className="text-sm text-slate-400">
              No stars yet. <Link to="/ingestion" className="text-accent-400 hover:underline">Upload a catalogue or FITS file</Link>,
              or try the real NASA demo data:
            </p>
            <DemoDataButton onDone={load} onError={setError} />
          </div>
        </Panel>
      )}

      {data && data.stars.length > 0 && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <label className="flex items-center gap-2 rounded-lg border border-space-600 bg-space-800 px-2.5 py-2">
              <Search size={14} className="text-slate-500" aria-hidden="true" />
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search stars"
                aria-label="Search stars"
                className="w-40 bg-transparent text-sm text-slate-200 placeholder:text-slate-500 focus:outline-none"
              />
            </label>
            <div className="flex rounded-lg border border-space-600 p-0.5 text-sm" role="group" aria-label="Filter by status">
              {STATUSES.map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => setStatus(s)}
                  aria-pressed={status === s}
                  className={`rounded-md px-3 py-1.5 ${status === s ? 'bg-space-700 text-white' : 'text-slate-400 hover:text-slate-200'}`}
                >
                  {s}
                </button>
              ))}
            </div>
            <span className="text-xs text-slate-500">
              {rows.length} of {data.stars.length} stars · from {data.files_used.length} file(s)
            </span>
            <a
              href={CATALOGUE_CSV_URL}
              download
              className="ml-auto flex items-center gap-2 rounded-lg bg-accent-600 px-3 py-2 text-sm font-medium text-white hover:bg-accent-500"
            >
              <Download size={15} aria-hidden="true" /> Download CSV
            </a>
          </div>

          {data.files_skipped.length > 0 && (
            <p className="text-xs text-amber-300">
              Skipped: {data.files_skipped.map((f) => `${f.file} (${f.reason})`).join('; ')}
            </p>
          )}

          <Panel className="overflow-x-auto p-0">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-space-700 text-xs text-slate-400">
                <tr>
                  <th className="w-8" />
                  {COLUMNS.map((c) => (
                    <th key={c.key} className="px-3 py-3 font-medium">
                      <button type="button" onClick={() => toggleSort(c.key)} className="hover:text-slate-200">
                        {c.label}
                        {sort.key === c.key && (sort.dir === 1 ? ' ↑' : ' ↓')}
                      </button>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-space-700/60">
                {rows.map((s) => {
                  const isOpen = open === s.object_id
                  return (
                    <Fragment key={s.object_id}>
                      <tr
                        onClick={() => setOpen(isOpen ? null : s.object_id)}
                        className="cursor-pointer text-slate-200 hover:bg-space-800/60"
                      >
                        <td className="pl-3 text-slate-500">
                          {isOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                        </td>
                        {COLUMNS.map((c) => (
                          <td key={c.key} className="whitespace-nowrap px-3 py-2.5">
                            {c.key === 'status' ? (
                              <StatusBadge status={s.status} />
                            ) : (
                              <span className={c.key === 'object_id' ? 'font-medium' : ''}>
                                {formatValue(c.show ? c.show(s) : s[c.key])}
                              </span>
                            )}
                          </td>
                        ))}
                      </tr>
                      {isOpen && (
                        <tr className="bg-space-800/40">
                          <td />
                          <td colSpan={COLUMNS.length} className="px-3 py-3">
                            <StarDetails star={s} />
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  )
                })}
              </tbody>
            </table>
          </Panel>
        </div>
      )}
    </>
  )
}

function StarDetails({ star }) {
  const items = [
    ['Also known as', star.aliases.join(', ')],
    ['Planets', star.planets.join(', ')],
    [
      'Other magnitudes',
      star.other_magnitudes.map((m) => `${formatValue(m.value)} (${m.band})`).join(', '),
    ],
    ['Position (degrees)', star.ra_deg != null ? `${star.ra_deg}, ${star.dec_deg}` : ''],
    ['Sources', star.sources.join(', ')],
  ].filter(([, v]) => v)

  return (
    <div className="space-y-3 text-xs">
      <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-1">
        {items.map(([label, value]) => (
          <div key={label} className="contents">
            <dt className="text-slate-500">{label}</dt>
            <dd className="text-slate-300">{value}</dd>
          </div>
        ))}
      </dl>
      {star.notes.length > 0 && (
        <ul className="list-disc space-y-1 pl-4 text-amber-200/90">
          {star.notes.map((n) => (
            <li key={n}>{n}</li>
          ))}
        </ul>
      )}
    </div>
  )
}
