import { CheckCircle2, Loader } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router'

import { getParsed } from '../api/client'
import FileSelect from '../components/FileSelect'
import PageHeader from '../components/PageHeader'
import Panel from '../components/Panel'
import Stat from '../components/Stat'
import ColumnsAndPreview from '../components/parsing/ColumnsAndPreview'
import { useUploads } from '../hooks/useUploads'
import { formatValue } from '../utils/format'

const DATA_TYPE_LABEL = {
  light_curve: 'Light curve',
  table: 'Table',
  image: 'Image',
  spectrum: 'Spectrum',
  header_only: 'Header only',
}

export default function ParsingPage({ step }) {
  const { files, error: listError } = useUploads()
  const [params, setParams] = useSearchParams()
  const fileId = params.get('file') ?? files[0]?.id ?? null

  const [result, setResult] = useState({ id: null, data: null, error: null })

  useEffect(() => {
    if (!fileId) return
    const controller = new AbortController()
    getParsed(fileId, { signal: controller.signal })
      .then((data) => setResult({ id: fileId, data, error: null }))
      .catch((err) => {
        if (!controller.signal.aborted) setResult({ id: fileId, data: null, error: err.message })
      })
    return () => controller.abort()
  }, [fileId])

  const loading = fileId && result.id !== fileId
  const data = result.id === fileId ? result.data : null
  const error = result.id === fileId ? result.error : null

  return (
    <>
      <PageHeader step={step.number} title="Read and clean data" description={step.description} />

      <div className="space-y-6">
        <Panel>
          {listError ? (
            <p className="text-sm text-rose-400">{listError}</p>
          ) : (
            <FileSelect files={files} value={fileId} onChange={(id) => setParams({ file: id })} />
          )}
        </Panel>

        {loading && (
          <p className="flex items-center gap-2 text-sm text-slate-400">
            <Loader size={16} className="animate-spin" aria-hidden="true" /> Reading file…
          </p>
        )}
        {error && (
          <Panel>
            <p className="text-sm text-rose-400">{error}</p>
          </Panel>
        )}

        {data && (
          <>
            <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
              <Stat label="Data type" value={DATA_TYPE_LABEL[data.data_type] ?? data.data_type} />
              <Stat
                label="Rows"
                value={data.rows_after.toLocaleString()}
                hint={data.rows_before !== data.rows_after ? `${data.rows_before.toLocaleString()} before cleaning` : undefined}
              />
              <Stat label="Columns" value={data.column_count} />
              <Stat label="Read from" value={data.table_source ?? '—'} />
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              {data.metadata.length > 0 && (
                <Panel title="File details">
                  <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-1.5 text-sm">
                    {data.metadata.map((m) => (
                      <div key={m.label} className="contents">
                        <dt className="text-slate-500">{m.label}</dt>
                        <dd className="text-slate-200">{formatValue(m.value)}</dd>
                      </div>
                    ))}
                  </dl>
                </Panel>
              )}
              <Panel title="Cleaning steps">
                <ul className="space-y-2 text-sm">
                  {data.cleaning.map((c, i) => (
                    <li key={i} className="flex gap-2">
                      <CheckCircle2 size={16} className="mt-0.5 shrink-0 text-emerald-400" aria-hidden="true" />
                      <span>
                        <span className="text-slate-200">{c.action}</span>
                        <span className="text-slate-500"> · {c.detail}</span>
                      </span>
                    </li>
                  ))}
                </ul>
              </Panel>
            </div>

            {data.columns.length > 0 && (
              <ColumnsAndPreview key={fileId} columns={data.columns} preview={data.preview} />
            )}

            {data.kind === 'fits' && (
              <Panel>
                <details>
                  <summary className="cursor-pointer text-sm font-semibold text-slate-200">
                    FITS structure and header ({data.header.length} keywords)
                  </summary>
                  <ul className="mt-3 space-y-1 text-xs text-slate-400">
                    {data.hdus.map((h) => (
                      <li key={h.index}>
                        HDU {h.index} · <span className="font-mono text-slate-300">{h.name}</span> · {h.type}
                        {h.rows !== undefined && ` · ${h.rows} rows × ${h.columns} columns`}
                        {h.shape && ` · shape ${h.shape.join(' × ')}`}
                      </li>
                    ))}
                  </ul>
                  <div className="mt-3 max-h-80 overflow-auto rounded-lg border border-space-700">
                    <table className="w-full text-left font-mono text-xs">
                      <tbody className="divide-y divide-space-700/60">
                        {data.header.map((card, i) => (
                          <tr key={i}>
                            <td className="px-3 py-1 text-accent-400">{card.key}</td>
                            <td className="px-3 py-1 text-slate-200">{formatValue(card.value)}</td>
                            <td className="px-3 py-1 text-slate-500">{card.comment}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </details>
              </Panel>
            )}
          </>
        )}
      </div>
    </>
  )
}
