import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router'

import BackendStatus from '../components/BackendStatus'
import PageHeader from '../components/PageHeader'
import Panel from '../components/Panel'
import { STEPS } from '../config/steps'
import { useBackendHealth } from '../hooks/useBackendHealth'

export default function HomePage() {
  const health = useBackendHealth()

  return (
    <>
      <PageHeader
        title="ASTROMIND – LLM"
        description="An LLM-powered intelligent astronomy data analysis and knowledge assistant. Demonstration dataset: the Kepler-186 stellar system."
      />

      <div className="space-y-6">
        <BackendStatus health={health} />

        <Panel title="Seven-stage analysis workflow">
          <ol className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {STEPS.map(({ number, path, title, description, icon: Icon }) => (
              <li key={path}>
                <Link
                  to={path}
                  className="group flex h-full flex-col gap-2 rounded-lg border border-space-700 bg-space-800/60 p-4 transition-colors hover:border-accent-500/50"
                >
                  <span className="flex items-center gap-2 text-sm font-medium text-slate-200">
                    <Icon size={16} className="text-accent-400" aria-hidden="true" />
                    {number}. {title}
                  </span>
                  <span className="flex-1 text-xs text-slate-400">{description}</span>
                  <span className="flex items-center gap-1 text-xs text-accent-400 opacity-0 transition-opacity group-hover:opacity-100">
                    Open <ArrowRight size={12} aria-hidden="true" />
                  </span>
                </Link>
              </li>
            ))}
          </ol>
        </Panel>
      </div>
    </>
  )
}
