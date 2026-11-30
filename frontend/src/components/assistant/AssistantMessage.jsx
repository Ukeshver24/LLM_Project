import { AlertTriangle, CheckCircle2, ExternalLink } from 'lucide-react'
import { useRef, useState } from 'react'

import { formatValue } from '../../utils/format'
import AnswerText from './AnswerText'

export default function AssistantMessage({ result }) {
  const [showAll, setShowAll] = useState(false)
  const [highlight, setHighlight] = useState(null)
  const refs = useRef({})

  const cited = new Set(result.cited)
  const sources = showAll ? result.sources : result.sources.filter((s) => cited.has(String(s.number)))
  const warnings = result.trace.filter((t) => t.status !== 'ok').length

  const handleCite = (label) => {
    if (label === 'Data') {
      setHighlight('Data')
      refs.current.Data?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
      return
    }
    setShowAll((v) => v || !cited.has(label))
    setHighlight(label)
    setTimeout(() => refs.current[label]?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }), 0)
  }

  return (
    <div className="space-y-3 rounded-xl border border-space-700 bg-space-900/80 p-4">
      <AnswerText text={result.answer} onCite={handleCite} />

      {result.cited.includes('General') && (
        <p className="text-xs text-amber-300/80">
          <span className="font-semibold">General</span> = from the AI's general astronomy knowledge, not from your
          uploaded data or the research papers. Check important facts in a textbook.
        </p>
      )}

      {result.cited.includes('Data') && result.catalogue.length > 0 && (
        <div
          ref={(el) => (refs.current.Data = el)}
          className={`rounded-lg border px-3 py-2 text-xs ${
            highlight === 'Data' ? 'border-emerald-500/60' : 'border-space-700'
          }`}
        >
          <p className="mb-1 font-medium text-emerald-300">[Data] from your uploaded catalogue</p>
          {result.catalogue.map((s) => (
            <p key={s.object_id} className="text-slate-400">
              {s.object_id}: {s.spectral_type ?? 'spectral type n/a'}, Teff {formatValue(s.teff_k)} K,{' '}
              mag {formatValue(s.magnitude)} ({s.magnitude_band ?? 'n/a'}) · {result.planets.filter((p) => p.host === s.object_id).length} planets
            </p>
          ))}
        </div>
      )}

      {result.sources.length > 0 && (
        <div>
          <div className="mb-1.5 flex items-center gap-3 text-xs">
            <span className="font-medium text-slate-400">
              {showAll ? `All ${result.sources.length} retrieved passages` : `Cited sources (${sources.length})`}
            </span>
            {result.sources.length > sources.length || showAll ? (
              <button type="button" onClick={() => setShowAll(!showAll)} className="text-slate-500 hover:text-slate-300">
                {showAll ? 'Show cited only' : `Show all ${result.sources.length}`}
              </button>
            ) : null}
          </div>
          <ol className="space-y-1.5">
            {sources.map((s) => (
              <li
                key={s.number}
                ref={(el) => (refs.current[String(s.number)] = el)}
                className={`rounded-lg border px-3 py-2 text-xs ${
                  highlight === String(s.number) ? 'border-accent-500/70 bg-accent-500/5' : 'border-space-700'
                }`}
              >
                <div className="flex flex-wrap items-center gap-x-2">
                  <span className="font-semibold text-accent-400">[{s.number}]</span>
                  <span className="font-medium text-slate-200">{s.citation}</span>
                  <span className="text-slate-500">p. {s.page} · {s.match_percent}% match</span>
                  <a href={s.url} target="_blank" rel="noreferrer" className="ml-auto flex items-center gap-1 text-accent-400 hover:underline">
                    Source <ExternalLink size={10} aria-hidden="true" />
                  </a>
                </div>
                <p className="mt-1 line-clamp-3 text-slate-400" title={s.text}>{s.text}</p>
              </li>
            ))}
          </ol>
        </div>
      )}

      <details className="text-xs">
        <summary className="cursor-pointer text-slate-500 hover:text-slate-300">
          How this answer was made{warnings > 0 && ` · ${warnings} warning${warnings > 1 ? 's' : ''}`}
        </summary>
        <ol className="mt-2 space-y-1.5">
          {result.trace.map((t, i) => (
            <li key={i} className="flex gap-2">
              {t.status === 'ok' ? (
                <CheckCircle2 size={14} className="mt-0.5 shrink-0 text-emerald-400" aria-hidden="true" />
              ) : (
                <AlertTriangle size={14} className="mt-0.5 shrink-0 text-amber-400" aria-hidden="true" />
              )}
              <span>
                <span className="text-slate-300">{i + 1}. {t.step}</span>
                <span className="text-slate-500"> · {t.detail}</span>
              </span>
            </li>
          ))}
        </ol>
      </details>
    </div>
  )
}
