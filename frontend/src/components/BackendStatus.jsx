import { CircleCheck, CircleX, Loader, RefreshCw } from 'lucide-react'

import Panel from './Panel'

export default function BackendStatus({ health }) {
  const { status, data, error, refresh } = health

  return (
    <Panel
      title="Backend Status"
      actions={
        <button
          type="button"
          onClick={refresh}
          className="flex items-center gap-1.5 rounded-md border border-space-600 px-2.5 py-1 text-xs text-slate-300 hover:bg-space-800"
        >
          <RefreshCw size={13} aria-hidden="true" /> Check again
        </button>
      }
    >
      {status === 'loading' && (
        <p className="flex items-center gap-2 text-sm text-slate-400">
          <Loader size={16} className="animate-spin" aria-hidden="true" /> Checking the backend…
        </p>
      )}

      {status === 'online' && (
        <div className="space-y-3">
          <p className="flex items-center gap-2 text-sm font-medium text-emerald-400">
            <CircleCheck size={18} aria-hidden="true" /> Backend is running
          </p>
          <dl className="grid grid-cols-2 gap-x-6 gap-y-2 text-sm sm:grid-cols-4">
            <Item label="App" value={data.app} />
            <Item label="Version" value={data.version} />
            <Item label="Environment" value={data.environment} />
            <Item
              label="AI service"
              value={data.llm_configured ? 'Configured' : 'Not configured yet'}
            />
          </dl>
        </div>
      )}

      {status === 'offline' && (
        <div className="space-y-2">
          <p className="flex items-center gap-2 text-sm font-medium text-rose-400">
            <CircleX size={18} aria-hidden="true" /> Backend is not reachable
          </p>
          <p className="text-sm text-slate-400">{error}</p>
          <p className="text-xs text-slate-500">
            Start it with:{' '}
            <code className="rounded bg-space-800 px-1.5 py-0.5 font-mono text-slate-300">
              cd backend; .venv\Scripts\python.exe -m uvicorn app.main:app --reload
            </code>
          </p>
        </div>
      )}
    </Panel>
  )
}

function Item({ label, value }) {
  return (
    <div>
      <dt className="text-xs text-slate-500">{label}</dt>
      <dd className="text-slate-200">{value}</dd>
    </div>
  )
}
