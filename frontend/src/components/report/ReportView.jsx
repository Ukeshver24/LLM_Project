import { AlertTriangle, Download, FileText } from 'lucide-react'

import { reportFileUrl } from '../../api/client'
import { formatDateTime, formatValue } from '../../utils/format'
import AnswerText from '../assistant/AnswerText'
import Panel from '../Panel'

const cell = 'px-3 py-1.5'

export default function ReportView({ report }) {
  const r = report
  const scrollToRef = (label) =>
    document.getElementById(label === 'Data' ? 'report-data' : `report-ref-${label}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' })

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex-1">
          <h2 className="text-lg font-semibold text-white">
            {r.target}
            {r.planet && <span className="text-slate-400"> / {r.planet}</span>}
          </h2>
          <p className="text-xs text-slate-500">Generated {formatDateTime(r.created_at)}</p>
        </div>
        <a href={reportFileUrl(r.id, 'report.pdf')} download
          className="flex items-center gap-2 rounded-lg bg-accent-600 px-3 py-2 text-sm font-medium text-white hover:bg-accent-500">
          <FileText size={15} aria-hidden="true" /> Download PDF
        </a>
        <a href={reportFileUrl(r.id, 'report.csv')} download
          className="flex items-center gap-2 rounded-lg border border-space-600 px-3 py-2 text-sm text-slate-200 hover:bg-space-800">
          <Download size={15} aria-hidden="true" /> Download CSV
        </a>
      </div>

      {r.warnings.length > 0 && (
        <div className="space-y-1 rounded-xl border border-amber-500/30 bg-amber-500/5 px-4 py-3 text-sm text-amber-200">
          {r.warnings.map((w) => (
            <p key={w} className="flex gap-2"><AlertTriangle size={15} className="mt-0.5 shrink-0" aria-hidden="true" />{w}</p>
          ))}
        </div>
      )}

      <section aria-label="Summary metrics" className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {r.metrics.map((m) => (
          <div key={m.key} className="rounded-xl border border-space-700 bg-space-900/80 px-4 py-3">
            <p className="text-xs text-slate-500">{m.label}</p>
            <p className="mt-1 text-base font-semibold text-slate-100">{formatValue(m.value)} {m.value != null && m.unit}</p>
            <p className="mt-1 text-[11px] leading-snug text-slate-500">{m.method}</p>
          </div>
        ))}
      </section>

      {r.narrative && (
        <Panel title="AI-generated narrative (preliminary)">
          <AnswerText text={r.narrative.text} onCite={scrollToRef} />
          <p className="mt-3 text-xs text-slate-500">
            Written by {r.narrative.model} using only your catalogue data [Data] and the numbered literature passages
            below. Verify important statements in the sources.
          </p>
        </Panel>
      )}

      {r.figures.length > 0 && (
        <Panel title="Figures">
          <div className="space-y-4">
            {r.figures.map((f) => (
              <figure key={f}>
                <img src={reportFileUrl(r.id, `${f}.png`)} alt={f === 'light_curve' ? `Folded light curve of ${r.planet}` : `Spectrum of ${r.target}`}
                  className="w-full rounded-lg bg-white" />
                <figcaption className="mt-1 text-xs text-slate-500">
                  {f === 'light_curve' && r.light_curve?.measurement &&
                    `${r.planet}: ${r.light_curve.measurement.transits_covered} transit(s), measured depth ${formatValue(r.light_curve.measurement.depth_ppm)} ± ${formatValue(r.light_curve.measurement.depth_err_ppm)} ppm (catalogue ${formatValue(r.light_curve.measurement.catalogue_depth_ppm)} ppm).`}
                  {f === 'spectrum' && r.spectrum &&
                    `LAMOST class ${r.spectrum.meta['Pipeline class'] ?? '—'}, radial velocity ${formatValue(r.spectrum.radial_velocity_kms)} km/s. Lines: ${r.spectrum.lines.map((l) => `${l.name} ${formatValue(l.depth_percent)}%`).join(', ')}.`}
                </figcaption>
              </figure>
            ))}
          </div>
        </Panel>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        {r.star && (
          <Panel title="Host star">
            <dl id="report-data" className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
              {[
                ['Object', `${r.star.object_id}${r.star.aliases.length ? ` (${r.star.aliases.join(', ')})` : ''}`],
                ['RA / Dec', `${r.star.ra_hms ?? '—'} / ${r.star.dec_dms ?? '—'}`],
                ['Magnitude', `${formatValue(r.star.magnitude)} (${r.star.magnitude_band ?? '—'})`],
                ['Spectral type', formatValue(r.star.spectral_type)],
                ['Teff', `${formatValue(r.star.teff_k)} K`],
                ['Status', r.star.status],
              ].map(([k, v]) => (
                <div key={k} className="contents">
                  <dt className="text-slate-500">{k}</dt>
                  <dd className="text-slate-200">{v}</dd>
                </div>
              ))}
            </dl>
          </Panel>
        )}
        {r.planets.length > 0 && (
          <Panel title="Planets" className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-slate-500">
                <tr>
                  <th className={cell}>Planet</th><th className={cell}>Period (d)</th><th className={cell}>Radius (R⊕)</th>
                  <th className={cell}>Insolation (S⊕)</th><th className={cell}>Teq (K)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-space-700/60 text-slate-300">
                {r.planets.map((p) => (
                  <tr key={p.name} className={p.name === r.planet ? 'text-white' : ''}>
                    <td className={cell}>{p.name}</td><td className={cell}>{formatValue(p.period_days)}</td>
                    <td className={cell}>{formatValue(p.radius_earth)}</td><td className={cell}>{formatValue(p.insolation_earth)}</td>
                    <td className={cell}>{formatValue(p.equilibrium_temp_k)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>
        )}
      </div>

      <Panel title="References">
        {r.references.length === 0 && <p className="text-sm text-slate-500">No literature passages were cited.</p>}
        <ol className="space-y-1.5 text-sm">
          {r.references.map((ref) => (
            <li key={ref.number} id={`report-ref-${ref.number}`} className="text-slate-300">
              <span className="font-semibold text-accent-400">[{ref.number}]</span> {ref.citation}, “{ref.title}”, {ref.venue} ({ref.year}), p. {ref.page}.
              {ref.doi && (
                <a href={`https://doi.org/${ref.doi}`} target="_blank" rel="noreferrer" className="ml-1 text-accent-400 hover:underline">doi:{ref.doi}</a>
              )}
            </li>
          ))}
        </ol>
        <details className="mt-3 text-xs text-slate-500">
          <summary className="cursor-pointer hover:text-slate-300">Data sources and acknowledgements</summary>
          <ul className="mt-2 space-y-1">
            {r.data_sources.map((s) => <li key={s}>{s}</li>)}
          </ul>
        </details>
      </Panel>
    </div>
  )
}
