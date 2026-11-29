import { Loader, Trash2 } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router'

import { createReport, deleteReport, getReport, getVisualizeTargets, listReports, listUploads } from '../api/client'
import DemoDataButton from '../components/DemoDataButton'
import PageHeader from '../components/PageHeader'
import Panel from '../components/Panel'
import ReportView from '../components/report/ReportView'
import { formatDateTime } from '../utils/format'

const selectClass =
  'rounded-lg border border-space-600 bg-space-800 px-3 py-2 text-sm text-slate-200 focus:border-accent-500 focus:outline-none'

export default function ReportPage({ step }) {
  const [targets, setTargets] = useState([])
  const [hasData, setHasData] = useState(true)
  const [target, setTarget] = useState('')
  const [planet, setPlanet] = useState('')
  const [includeAi, setIncludeAi] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [report, setReport] = useState(null)
  const [history, setHistory] = useState([])
  const [params, setParams] = useSearchParams() // ?id=<report id> opens a saved report
  const openId = params.get('id')

  useEffect(() => {
    if (!openId || report?.id === openId) return
    const controller = new AbortController()
    getReport(openId, { signal: controller.signal })
      .then(setReport)
      .catch((err) => !controller.signal.aborted && setError(err.message))
    return () => controller.abort()
  }, [openId, report?.id])

  const refresh = useCallback(async () => {
    try {
      const [t, up, reps] = await Promise.all([getVisualizeTargets(), listUploads(), listReports()])
      setTargets(t.targets)
      setHasData(up.files.length > 0)
      setHistory(reps.reports)
      setTarget((cur) => cur || t.targets[0]?.name || '')
      setPlanet((cur) => cur || (t.targets[0]?.planets.find((p) => p.planet === 'Kepler-186 f') ?? t.targets[0]?.planets.at(-1))?.planet || '')
    } catch (err) {
      setError(err.message)
    }
  }, [])

  useEffect(() => {
    const t = setTimeout(refresh, 0)
    return () => clearTimeout(t)
  }, [refresh])

  const planets = targets.find((t) => t.name === target)?.planets ?? []

  const generate = async () => {
    setBusy(true)
    setError(null)
    try {
      const created = await createReport(target, planet, includeAi)
      setReport(created)
      setParams({ id: created.id })
      setHistory((await listReports()).reports)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const open = (id) => setParams({ id })

  const remove = async (id) => {
    if (!window.confirm('Delete this report?')) return
    try {
      await deleteReport(id)
      if (report?.id === id) {
        setReport(null)
        setParams({})
      }
      setHistory((await listReports()).reports)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <PageHeader step={step.number} title="Insight report" description={step.description} />
      <div className="space-y-6">
        {!hasData && (
          <Panel>
            <div className="flex flex-wrap items-center gap-3 text-sm text-amber-200">
              <span className="flex-1">No catalogue data uploaded yet. Load the demo data so the report can include stellar parameters.</span>
              <DemoDataButton onDone={refresh} onError={setError} />
            </div>
          </Panel>
        )}

        <Panel>
          <div className="flex flex-wrap items-end gap-4 text-sm">
            <label className="flex flex-col gap-1">
              <span className="text-xs text-slate-400">Star</span>
              <select value={target} onChange={(e) => { setTarget(e.target.value); setPlanet(targets.find((t) => t.name === e.target.value)?.planets.at(-1)?.planet ?? '') }} className={selectClass}>
                {targets.map((t) => <option key={t.name} value={t.name}>{t.name}</option>)}
              </select>
            </label>
            <label className="flex flex-col gap-1">
              <span className="text-xs text-slate-400">Planet</span>
              <select value={planet} onChange={(e) => setPlanet(e.target.value)} className={selectClass}>
                <option value="">None (star only)</option>
                {planets.map((p) => <option key={p.planet} value={p.planet}>{p.planet}</option>)}
              </select>
            </label>
            <label className="flex items-center gap-2 pb-2 text-slate-300">
              <input type="checkbox" checked={includeAi} onChange={(e) => setIncludeAi(e.target.checked)} className="accent-accent-500" />
              Include AI summary (Gemini)
            </label>
            <button type="button" onClick={generate} disabled={busy || !target}
              className="ml-auto rounded-lg bg-accent-600 px-4 py-2 font-medium text-white hover:bg-accent-500 disabled:opacity-40">
              {busy ? 'Generating…' : 'Generate report'}
            </button>
          </div>
          {busy && (
            <p className="mt-3 flex items-center gap-2 text-xs text-slate-400">
              <Loader size={14} className="animate-spin" aria-hidden="true" />
              Measuring the transit, reading the spectrum{includeAi ? ', writing the AI summary' : ''} and building the PDF (about 10–30 s)…
            </p>
          )}
          {error && <p className="mt-3 text-sm text-rose-400">{error}</p>}
        </Panel>

        {report && <ReportView report={report} />}

        {history.length > 0 && (
          <Panel title="Saved reports">
            <ul className="divide-y divide-space-700 text-sm">
              {history.map((h) => (
                <li key={h.id} className="flex items-center gap-3 py-2">
                  <button type="button" onClick={() => open(h.id)} className={`flex-1 text-left hover:text-white ${report?.id === h.id ? 'text-accent-400' : 'text-slate-300'}`}>
                    {h.target}{h.planet ? ` / ${h.planet}` : ''}
                    <span className="ml-2 text-xs text-slate-500">{formatDateTime(h.created_at)}{h.has_narrative ? '' : ' · no AI summary'}</span>
                  </button>
                  <button type="button" onClick={() => remove(h.id)} aria-label="Delete report"
                    className="rounded-md p-1.5 text-slate-500 hover:bg-space-800 hover:text-rose-400">
                    <Trash2 size={15} aria-hidden="true" />
                  </button>
                </li>
              ))}
            </ul>
          </Panel>
        )}
      </div>
    </>
  )
}
