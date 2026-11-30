// Planet facts from the uploaded NASA tables: name, temperature, size, orbit.
const COLUMNS = [
  { key: 'name', label: 'Planet' },
  { key: 'equilibrium_temp_k', label: 'Temperature (K)', num: true },
  { key: 'radius_earth', label: 'Size (× Earth)', num: true },
  { key: 'period_days', label: 'Year length (days)', num: true },
  { key: 'semi_major_axis_au', label: 'Distance from star (AU)', num: true },
  { key: 'insolation_earth', label: 'Starlight (× Earth)', num: true },
  { key: 'discovery_year', label: 'Discovered', num: true },
]

function show(value, key) {
  if (value === null || value === undefined || value === '') return '—'
  if (typeof value !== 'number') return String(value)
  if (key === 'discovery_year' || key === 'equilibrium_temp_k') return String(Math.round(value))
  return String(Number(value.toPrecision(3)))
}

export default function PlanetTable({ planets }) {
  if (!planets.length) return <p className="text-sm text-slate-400">No planets found in your data.</p>
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-space-700 text-left text-xs text-slate-400">
            {COLUMNS.map((c) => (
              <th key={c.key} className={`px-2 py-2 font-medium ${c.num ? 'text-right' : ''}`}>
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-space-800">
          {planets.map((p) => (
            <tr key={p.name} className="text-slate-300">
              {COLUMNS.map((c) => (
                <td
                  key={c.key}
                  className={`px-2 py-1.5 ${c.num ? 'text-right tabular-nums' : 'font-medium text-slate-100'}`}
                >
                  {show(p[c.key], c.key)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-2 text-xs text-slate-500">
        Temperature = equilibrium temperature estimated by NASA (not measured). — = not in the data.
      </p>
    </div>
  )
}
