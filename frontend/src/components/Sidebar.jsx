import { Telescope, User } from 'lucide-react'
import { NavLink } from 'react-router'

import { STEPS } from '../config/steps'

const USER_NAME = import.meta.env.VITE_USER_NAME || 'AstroMind User'

function todayLabel() {
  const d = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${pad(d.getDate())}-${pad(d.getMonth() + 1)}-${d.getFullYear()}`
}

export default function Sidebar() {
  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-space-700 bg-space-900">
      <NavLink to="/" className="flex items-center gap-3 px-5 py-5">
        <span className="grid size-9 place-items-center rounded-full bg-accent-500/15 text-accent-400">
          <Telescope size={20} aria-hidden="true" />
        </span>
        <span className="text-lg font-semibold tracking-wide text-white">AstroMind</span>
      </NavLink>

      <nav aria-label="Workflow steps" className="flex-1 space-y-1 px-3">
        {STEPS.map(({ path, label, icon: Icon, number }) => (
          <NavLink
            key={path}
            to={path}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors ${
                isActive
                  ? 'bg-accent-500/15 font-medium text-accent-400'
                  : 'text-slate-400 hover:bg-space-800 hover:text-slate-200'
              }`
            }
          >
            <Icon size={18} aria-hidden="true" />
            <span className="flex-1">{label}</span>
            <span className="text-xs text-slate-600">{number}</span>
          </NavLink>
        ))}
      </nav>

      <div className="flex items-center gap-3 border-t border-space-700 px-5 py-4">
        <span className="grid size-8 place-items-center rounded-full bg-space-700 text-slate-300">
          <User size={16} aria-hidden="true" />
        </span>
        <div className="leading-tight">
          <p className="text-sm text-slate-200">{USER_NAME}</p>
          <p className="text-xs text-slate-500">{todayLabel()}</p>
        </div>
      </div>
    </aside>
  )
}
