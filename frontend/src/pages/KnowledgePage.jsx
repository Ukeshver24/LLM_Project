import { BookOpen, Loader, RefreshCw, Search } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'

import { buildKnowledgeIndex, getKnowledgeStatus, getPlanets, searchKnowledge } from '../api/client'
import PageHeader from '../components/PageHeader'
import Panel from '../components/Panel'
import PlanetTable from '../components/knowledge/PlanetTable'
import SourceCard from '../components/knowledge/SourceCard'
import { formatDateTime } from '../utils/format'

const EXAMPLES = [
  'Kepler-186',
  'Is Kepler-186f in the habitable zone?',
  'What does the PDCSAP_FLUX column contain?',
  'How was Kepler-452b validated?',
]

export default function KnowledgePage({ step }) {
  const [status, setStatus] = useState(null)
  const [statusError, setStatusError] = useState(null)
  const [query, setQuery] = useState('')
  const [search, setSearch] = useState({ loading: false, results: null, error: null, query: '' })
  const [planets, setPlanets] = useState(null)

  useEffect(() => {
    getPlanets()
      .then((d) => setPlanets(d.planets))
      .catch(() => setPlanets([]))
  }, [])

  const loadStatus = useCallback(async () => {
    try {
      setStatus(await getKnowledgeStatus())
      setStatusError(null)
    } catch (err) {
      setStatusError(err.message)
    }
  }, [])

  useEffect(() => {
    const t = setTimeout(loadStatus, 0)
    return () => clearTimeout(t)
  }, [loadStatus])

  // While the index is building, check progress every 1.5 s.
  const building = status?.build.status === 'building'
  useEffect(() => {
    if (!building) return
    const t = setInterval(loadStatus, 1500)
    return () => clearInterval(t)
  }, [building, loadStatus])

  const startBuild = async () => {
    try {
      setStatus(await buildKnowledgeIndex())
    } catch (err) {
      setStatusError(err.message)
    }
  }

  const runSearch = async (text) => {
    const q = (text ?? query).trim()
    if (!q) return
    setQuery(q)
    setSearch({ loading: true, results: null, error: null, query: q })
    try {
      const data = await searchKnowledge(q)
      setSearch({ loading: false, results: data.results, data: data.data, error: null, query: q })
    } catch (err) {
      setSearch({ loading: false, results: null, data: null, error: err.message, query: q })
    }
  }

  const ready = status?.index && !building
  const downloaded = status?.documents.filter((d) => d.downloaded).length ?? 0

  return (
    <>
      <PageHeader step={step.number} title="Search astronomy literature" description={step.description} />

      <div className="space-y-6">
        <Panel>
          {statusError && <p className="mb-3 text-sm text-rose-400">{statusError}</p>}
          {!status && !statusError && <p className="text-sm text-slate-400">Checking the knowledge base…</p>}
          {status && (
            <div className="flex flex-wrap items-center gap-4">
              <BookOpen size={20} className="text-accent-400" aria-hidden="true" />
              <div className="flex-1 text-sm">
                {building ? (
                  <BuildProgress build={status.build} />
                ) : status.index ? (
                  <p className="text-slate-300">
                    <span className="font-medium text-slate-100">{status.index.documents.length} documents</span>
                    {' · '}
                    {status.index.chunk_count.toLocaleString()} passages indexed · built{' '}
                    {formatDateTime(status.index.built_at)}
                  </p>
                ) : (
                  <p className="text-slate-300">
                    The knowledge base is not built yet ({downloaded} of {status.documents.length} documents downloaded).
                  </p>
                )}
                {status.build.status === 'error' && (
                  <p className="mt-1 text-rose-400">{status.build.error}</p>
                )}
              </div>
              {!building && (
                <button
                  type="button"
                  onClick={startBuild}
                  className={`flex items-center gap-2 rounded-lg px-3 py-2 text-sm ${
                    status.index
                      ? 'border border-space-600 text-slate-300 hover:bg-space-800'
                      : 'bg-accent-600 font-medium text-white hover:bg-accent-500'
                  }`}
                >
                  <RefreshCw size={14} aria-hidden="true" /> {status.index ? 'Rebuild index' : 'Build index'}
                </button>
              )}
            </div>
          )}
        </Panel>

        <Panel>
          <form
            onSubmit={(e) => {
              e.preventDefault()
              runSearch()
            }}
            className="flex gap-2"
          >
            <label className="flex flex-1 items-center gap-2 rounded-lg border border-space-600 bg-space-800 px-3 focus-within:border-accent-500">
              <Search size={16} className="text-slate-500" aria-hidden="true" />
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Ask a question or type search words"
                aria-label="Search the knowledge base"
                maxLength={1000}
                className="flex-1 bg-transparent py-2.5 text-sm text-slate-200 placeholder:text-slate-500 focus:outline-none"
              />
            </label>
            <button
              type="submit"
              disabled={!ready || search.loading}
              className="rounded-lg bg-accent-600 px-4 text-sm font-medium text-white hover:bg-accent-500 disabled:opacity-40"
            >
              Search
            </button>
          </form>
          <div className="mt-3 flex flex-wrap gap-2">
            {EXAMPLES.map((ex) => (
              <button
                key={ex}
                type="button"
                disabled={!ready || search.loading}
                onClick={() => runSearch(ex)}
                className="rounded-full border border-space-600 px-3 py-1 text-xs text-slate-400 hover:border-accent-500 hover:text-slate-200 disabled:opacity-40"
              >
                {ex}
              </button>
            ))}
          </div>
        </Panel>

        {search.loading && (
          <p className="flex items-center gap-2 text-sm text-slate-400">
            <Loader size={16} className="animate-spin" aria-hidden="true" /> Searching…
          </p>
        )}
        {search.error && <p className="text-sm text-rose-400">{search.error}</p>}
        {search.data?.stars.length > 0 && <FoundInData data={search.data} />}
        {search.results && (
          <section>
            <h2 className="mb-1 text-sm font-semibold text-slate-200">
              {search.results.length} passages for “{search.query}”
            </h2>
            <p className="mb-3 text-xs text-slate-500">
              Ranked by meaning; passages that name the object or keyword you asked about come first.
              Match % = how similar the passage is in meaning to your question.
            </p>
            <ol className="space-y-3">
              {search.results.map((hit, i) => (
                <SourceCard key={hit.chunk_id} hit={hit} index={i + 1} />
              ))}
            </ol>
          </section>
        )}

        <Panel title={`All planets in your data${planets ? ` (${planets.length})` : ''}`}>
          {planets === null ? (
            <p className="text-sm text-slate-400">Loading planets…</p>
          ) : planets.length === 0 ? (
            <p className="text-sm text-slate-400">
              No planet table uploaded yet. Load the demo data on Step 1 to see the planets here.
            </p>
          ) : (
            <PlanetTable planets={planets} />
          )}
        </Panel>

        {status && (
          <Panel>
            <details>
              <summary className="cursor-pointer text-sm font-semibold text-slate-200">
                Library ({status.documents.length} documents)
              </summary>
              <ul className="mt-3 divide-y divide-space-700 text-sm">
                {status.documents.map((d) => (
                  <li key={d.id} className="flex flex-wrap items-baseline gap-x-3 py-2">
                    <span className="font-medium text-slate-200">{d.citation}</span>
                    <span className="flex-1 text-slate-400">{d.title}</span>
                    <span className="text-xs text-slate-500">
                      {d.downloaded ? (d.chunks != null ? `${d.pages} pages · ${d.chunks} passages` : 'not indexed') : 'not downloaded'}
                    </span>
                  </li>
                ))}
              </ul>
            </details>
          </Panel>
        )}
      </div>
    </>
  )
}

// Facts about the star(s) named in the search, taken from the uploaded NASA data.
function FoundInData({ data }) {
  return (
    <Panel title="From your data">
      <div className="space-y-4">
        {data.stars.map((s) => {
          const ps = data.planets.filter((p) => p.host === s.object_id)
          return (
            <div key={s.object_id}>
              <p className="text-base font-semibold text-slate-100">{s.object_id}</p>
              <dl className="mt-2 grid grid-cols-2 gap-x-6 gap-y-1 text-sm sm:grid-cols-4">
                <Fact label="Star temperature" value={s.teff_k != null ? `${Math.round(s.teff_k)} K` : null} />
                <Fact label="Star type" value={s.spectral_type} />
                <Fact
                  label="Brightness (mag)"
                  value={s.magnitude != null ? `${Number(s.magnitude.toFixed(2))} ${s.magnitude_band ?? ''}` : null}
                />
                <Fact label="Planets" value={String(ps.length)} />
              </dl>
              {ps.length > 0 && (
                <div className="mt-3">
                  <PlanetTable planets={ps} />
                </div>
              )}
            </div>
          )
        })}
      </div>
    </Panel>
  )
}

function Fact({ label, value }) {
  return (
    <div>
      <dt className="text-xs text-slate-500">{label}</dt>
      <dd className="text-slate-200">{value || '—'}</dd>
    </div>
  )
}

function BuildProgress({ build }) {
  const pct = build.total ? Math.round((build.done / build.total) * 100) : 0
  return (
    <div>
      <p className="mb-1.5 flex items-center gap-2 text-slate-300">
        <Loader size={14} className="animate-spin" aria-hidden="true" />
        {build.step ?? 'Building'}… {build.total > 0 && `${build.done} / ${build.total}`}
      </p>
      <div className="h-1.5 overflow-hidden rounded-full bg-space-700">
        <div className="h-full bg-accent-500 transition-all" style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}
