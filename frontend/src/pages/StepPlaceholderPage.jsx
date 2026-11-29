import { Construction } from 'lucide-react'

import PageHeader from '../components/PageHeader'
import Panel from '../components/Panel'

// Temporary page for workflow steps that have not been built yet.
export default function StepPlaceholderPage({ step }) {
  return (
    <>
      <PageHeader step={step.number} title={step.title} description={step.description} />
      <Panel>
        <p className="flex items-center gap-2 text-sm text-slate-400">
          <Construction size={18} className="text-amber-400" aria-hidden="true" />
          This module is built in development Phase {step.phase}.
        </p>
      </Panel>
    </>
  )
}
