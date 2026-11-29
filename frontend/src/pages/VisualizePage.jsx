import { Download, Info, Loader } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router'

import { getLightCurve, getSpectrum, getVisualizeTargets } from '../api/client'
import LightCurveChart from '../components/charts/LightCurveChart'
import SpectrumChart from '../components/charts/SpectrumChart'
import { downloadCsv } from '../components/charts/chartTheme'
import PageHeader from '../components/PageHeader'
import Panel from '../components/Panel'
import Stat from '../components/Stat'
import { formatValue } from '../utils/format'

const selectClass =
  'rounded-lg border border-space-600 bg-space-800 px-3 py-2 text-sm text-slate-200 focus:border-accent-500 focus:outline-none'

// Fetch helper: re-runs when `deps` change, ignores stale answers.
function useFetch(fn, deps) {
  const [state, setState] = useState({ key: null, data: null, error: null })
  const key = JSON.stringify(deps)
  useEffect(() => {
    if (deps.some((d) => d === undefined)) return
    const controller = new AbortController()
    fn(controller.signal)
      .then((data) => setState({ key, data, error: null }))
      .catch((err) => !controller.signal.aborted && setState({ key, data: null, error: err.message }))
    return () => controller.abort()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key])
  const current = state.key === key
  return { data: current ? state.data : null, error: current ? state.error : null, loading: !current }
}

export default function VisualizePage({ step }) {
  const targetsQuery = useFetch((signal) => getVisualizeTargets({ signal }), [])
  const targets = targetsQuery.data?.targets ?? []
  // The chosen star is kept in the address (e.g. /visualize?star=Kepler-62).
  const [params, setParams] = useSearchParams()
  const target = targets.find((t) => t.name === params.get('star')) ?? targets[0]
  const setChosen = (name) => setParams({ star: name })

  return (
    <>
      <PageHeader step={step.number} title="Light curves & spectra" description={step.description} />
      <div className="space-y-6">
        <Panel>
          {targetsQuery.error && <p className="text-sm text-rose-400">{targetsQuery.error}</p>}
          {targetsQuery.loading && <p className="text-sm text-slate-400">Loading available data…</p>}
          {target && (
            <label className="flex flex-wrap items-center gap-3 text-sm">
              <span className="text-slate-400">Star</span>
              <select value={target.name} onChange={(e) => setChosen(e.target.value)} className={`${selectClass} min-w-56`}>
                {targets.map((t) => (
                  <option key={t.name} value={t.name}>
                    {t.name} · {t.light_curves.length} light curve file{t.light_curves.length === 1 ? '' : 's'} ·{' '}
                    {t.spectra.length ? 'spectrum' : 'no spectrum'}
                  </option>
                ))}
              </select>
            </label>
          )}
        </Panel>

        {target && <LightCurvePanel key={`lc-${target.name}`} target={target} />}
        {target && <SpectrumPanel key={`sp-${target.name}`} target={target} />}
      </div>
    </>
  )
}

function LightCurvePanel({ target }) {
  const planets = target.planets
  const defaultPlanet = planets.find((p) => p.planet === 'Kepler-186 f')?.planet ?? planets.at(-1)?.planet ?? ''
  const [planet, setPlanet] = useState(defaultPlanet)
  const [bin, setBin] = useState(60)
  const hasLc = target.light_curves.length > 0
  const { data, error, loading } = useFetch(
    (signal) => getLightCurve(target.name, planet, bin, { signal }),
    hasLc ? [target.name, planet, bin] : [undefined],
  )

  if (!hasLc) {
    return (
      <Panel title="Light curve">
        <p className="text-sm text-slate-400">No light curve available for {target.name}.</p>
      </Panel>
    )
  }

  const folded = Boolean(planet && data?.folded)
  const m = data?.measurement
  const exportData = () => {
    const rows = (folded ? data.folded : data.full).map((p) => [p.x, p.y])
    downloadCsv(
      `${target.name}_${folded ? planet.replace(' ', '_') + '_folded' : 'light_curve'}.csv`,
      [folded ? 'hours_from_mid_transit' : 'time_bkjd', 'relative_flux'],
      rows,
    )
  }

  return (
    <Panel
      title="Light curve"
      actions={
        data && (
          <button type="button" onClick={exportData} className="flex items-center gap-1.5 text-xs text-slate-400 hover:text-slate-200">
            <Download size={13} aria-hidden="true" /> Download data (CSV)
          </button>
        )
      }
    >
      <div className="mb-4 flex flex-wrap items-center gap-4 text-sm">
        <label className="flex items-center gap-2">
          <span className="text-slate-400">Fold on planet</span>
          <select value={planet} onChange={(e) => setPlanet(e.target.value)} className={selectClass}>
            <option value="">None (show full light curve)</option>
            {planets.map((p) => (
              <option key={p.planet} value={p.planet}>
                {p.planet} · {p.period_days.toFixed(2)} d orbit
              </option>
            ))}
          </select>
        </label>
        {planet && (
          <label className="flex items-center gap-2">
            <span className="text-slate-400">Smoothing</span>
            <input type="range" min={15} max={180} step={15} value={bin}
              onChange={(e) => setBin(Number(e.target.value))} aria-label="Bin width in minutes" className="accent-accent-500" />
            <span className="w-14 text-xs text-slate-400">{bin} min</span>
          </label>
        )}
        {loading && <Loader size={15} className="animate-spin text-slate-400" aria-label="Loading" />}
      </div>

      {error && <p className="text-sm text-rose-400">{error}</p>}
      {data && (
        <>
          <LightCurveChart
            folded={folded}
            points={folded ? data.folded : data.full}
            binned={folded ? data.binned : []}
            model={folded ? data.model : []}
            durationHours={data.ephemeris?.duration_hours}
            xLabel={folded ? `Hours from mid-transit of ${planet}` : data.time_unit}
          />
          <p className="mt-1 text-xs text-slate-500">
            {data.points.toLocaleString()} measurements from {data.files.length} file(s) ({data.segments.length} Kepler
            quarter{data.segments.length === 1 ? '' : 's'}), each normalised and divided by a 1-day running median.
          </p>

          {folded && m && (
            <div className="mt-4 space-y-3">
              <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
                <Stat label="Transits in the data" value={m.transits_covered} hint={`${m.points_in_transit} points in transit`} />
                <Stat label="Measured depth" value={m.depth_ppm != null ? `${m.depth_ppm} ± ${m.depth_err_ppm} ppm` : '—'} hint="from this light curve" />
                <Stat label="Catalogue depth" value={data.ephemeris.catalogue_depth_ppm != null ? `${Math.round(data.ephemeris.catalogue_depth_ppm)} ppm` : '—'} hint="NASA KOI table" />
                <Stat label="Signal-to-noise" value={formatValue(m.snr)} hint={m.difference_sigma != null ? `difference to catalogue: ${m.difference_sigma}σ` : undefined} />
              </div>
              <p className="flex gap-2 text-xs text-slate-500">
                <Info size={14} className="mt-0.5 shrink-0" aria-hidden="true" />
                {m.note ??
                  `Depth = median flux in the central 80% of the transit compared with the flux just outside it. The catalogue fits a full transit model, so the measured value is usually a little smaller (Kepler's 30-minute exposures also smooth the dip). Period ${data.ephemeris.period_days.toFixed(4)} d and duration ${data.ephemeris.duration_hours.toFixed(2)} h are from the KOI catalogue.`}
              </p>
            </div>
          )}
        </>
      )}
    </Panel>
  )
}

function SpectrumPanel({ target }) {
  const [ref, setRef] = useState(target.spectra[0]?.ref)
  const [smooth, setSmooth] = useState(1)
  const has = target.spectra.length > 0
  const { data, error, loading } = useFetch((signal) => getSpectrum(ref, smooth, { signal }), has ? [ref, smooth] : [undefined])

  if (!has) {
    return (
      <Panel title="Stellar spectrum">
        <p className="flex gap-2 text-sm text-slate-400">
          <Info size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
          No public spectrum is available for {target.name}. Kepler measured only brightness, and the LAMOST DR6 survey
          did not observe this star. Upload a 1-D spectrum (FITS or CSV with wavelength and flux columns) to view one.
        </p>
      </Panel>
    )
  }

  const exportData = () =>
    downloadCsv(`${target.name}_spectrum.csv`, ['wavelength_angstrom', 'relative_intensity'], data.points.map((p) => [p.x, p.y]))

  return (
    <Panel
      title="Stellar spectrum"
      actions={
        data && (
          <button type="button" onClick={exportData} className="flex items-center gap-1.5 text-xs text-slate-400 hover:text-slate-200">
            <Download size={13} aria-hidden="true" /> Download data (CSV)
          </button>
        )
      }
    >
      <div className="mb-4 flex flex-wrap items-center gap-4 text-sm">
        {target.spectra.length > 1 && (
          <select value={ref} onChange={(e) => setRef(e.target.value)} className={selectClass} aria-label="Spectrum file">
            {target.spectra.map((s) => (
              <option key={s.ref} value={s.ref}>{s.label}</option>
            ))}
          </select>
        )}
        <label className="flex items-center gap-2">
          <span className="text-slate-400">Smoothing</span>
          <input type="range" min={1} max={15} step={2} value={smooth}
            onChange={(e) => setSmooth(Number(e.target.value))} aria-label="Smoothing in pixels" className="accent-accent-500" />
          <span className="w-16 text-xs text-slate-400">{smooth === 1 ? 'off' : `${smooth} pixels`}</span>
        </label>
        {loading && <Loader size={15} className="animate-spin text-slate-400" aria-label="Loading" />}
      </div>

      {error && <p className="text-sm text-rose-400">{error}</p>}
      {data && (
        <>
          <SpectrumChart points={data.points} lines={data.lines.filter((l) => l.depth_percent != null)} />
          <div className="mt-4 grid gap-6 lg:grid-cols-2">
            <table className="w-full text-left text-sm">
              <thead className="text-xs text-slate-500">
                <tr>
                  <th className="py-1 font-medium">Absorption line</th>
                  <th className="py-1 font-medium">Observed at (Å)</th>
                  <th className="py-1 font-medium">Depth</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-space-700/60 text-slate-300">
                {data.lines.map((l) => (
                  <tr key={l.name}>
                    <td className="py-1.5">{l.name}</td>
                    <td className="py-1.5">{l.wavelength.toFixed(1)}</td>
                    <td className="py-1.5">{l.depth_percent != null ? `${l.depth_percent}%` : 'outside range'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
              {Object.entries(data.meta).map(([k, v]) => (
                <div key={k} className="contents">
                  <dt className="text-slate-500">{k}</dt>
                  <dd className="text-slate-200">{formatValue(v)}</dd>
                </div>
              ))}
              {data.radial_velocity_kms != null && (
                <div className="contents">
                  <dt className="text-slate-500">Radial velocity</dt>
                  <dd className="text-slate-200">{data.radial_velocity_kms} km/s</dd>
                </div>
              )}
            </dl>
          </div>
          <p className="mt-3 flex gap-2 text-xs text-slate-500">
            <Info size={14} className="mt-0.5 shrink-0" aria-hidden="true" />
            Wavelengths in {data.wavelength_frame}. Line markers are shifted by the star's radial velocity
            {data.radial_velocity_kms != null ? ` (${data.radial_velocity_kms} km/s)` : ''}. Cooler stars show stronger
            metal lines (Mg I, Na I); hotter stars stronger hydrogen lines (H-alpha, H-beta). The pipeline class comes from
            LAMOST's template fit and can differ slightly from the NASA archive's spectral type.
          </p>
        </>
      )}
    </Panel>
  )
}
