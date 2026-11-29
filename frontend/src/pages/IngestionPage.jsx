import { X } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'

import { deleteUpload, listUploads, uploadFile } from '../api/client'
import DemoDataButton from '../components/DemoDataButton'
import PageHeader from '../components/PageHeader'
import Panel from '../components/Panel'
import ActivityLog from '../components/upload/ActivityLog'
import FileList from '../components/upload/FileList'
import FilePicker from '../components/upload/FilePicker'
import { formatBytes } from '../utils/format'

const DEFAULT_LIMITS = { maxMb: 50, extensions: ['.fits', '.fit', '.fts', '.csv', '.tsv', '.txt'] }

const entry = (level, message) => ({ time: new Date().toISOString(), level, message })

export default function IngestionPage({ step }) {
  const [files, setFiles] = useState([])
  const [limits, setLimits] = useState(DEFAULT_LIMITS)
  const [loadError, setLoadError] = useState(null)
  const [selected, setSelected] = useState(null)
  const [progress, setProgress] = useState(null) // null = not uploading
  const [log, setLog] = useState([])
  const [deletingId, setDeletingId] = useState(null)

  const addLog = (...entries) => setLog((prev) => [...prev, ...entries])

  const refresh = useCallback(async () => {
    try {
      const data = await listUploads()
      setFiles(data.files)
      setLimits({ maxMb: data.max_upload_mb, extensions: data.allowed_extensions })
      setLoadError(null)
    } catch (err) {
      setLoadError(err.message)
    }
  }, [])

  useEffect(() => {
    const t = setTimeout(refresh, 0)
    return () => clearTimeout(t)
  }, [refresh])

  // Quick checks in the browser; the backend checks everything again.
  const handleSelect = (file) => {
    const ext = file.name.includes('.') ? `.${file.name.split('.').pop().toLowerCase()}` : ''
    if (!limits.extensions.includes(ext)) {
      addLog(entry('ERROR', `'${file.name}': file type '${ext || 'none'}' is not supported.`))
      return
    }
    if (file.size > limits.maxMb * 1024 * 1024) {
      addLog(entry('ERROR', `'${file.name}' is larger than the ${limits.maxMb} MB limit.`))
      return
    }
    setSelected(file)
  }

  const handleUpload = async () => {
    if (!selected) return
    setProgress(0)
    addLog(entry('INFO', `Uploading '${selected.name}'…`))
    try {
      const result = await uploadFile(selected, setProgress)
      addLog(...result.log)
      setSelected(null)
      await refresh()
    } catch (err) {
      addLog(entry('ERROR', err.message))
    } finally {
      setProgress(null)
    }
  }

  const handleDelete = async (file) => {
    if (!window.confirm(`Delete '${file.original_name}'?`)) return
    setDeletingId(file.id)
    try {
      await deleteUpload(file.id)
      addLog(entry('INFO', `Deleted '${file.original_name}'.`))
      await refresh()
    } catch (err) {
      addLog(entry('ERROR', err.message))
    } finally {
      setDeletingId(null)
    }
  }

  const handleDemo = async (result) => {
    addLog(
      ...result.added.map((name) => entry('SUCCESS', `Added demo file '${name}'.`)),
      ...result.skipped.map((name) => entry('INFO', `'${name}' is already uploaded.`)),
    )
    await refresh()
  }

  const uploading = progress !== null

  return (
    <>
      <PageHeader step={step.number} title="Upload data" description={step.description} />

      <div className="space-y-6">
        <Panel>
          {loadError && <p className="mb-4 text-sm text-rose-400">{loadError}</p>}

          {!selected ? (
            <>
              <FilePicker
                accept={limits.extensions.join(',')}
                hint={`FITS, CSV, TSV or TXT · up to ${limits.maxMb} MB`}
                disabled={uploading}
                onSelect={handleSelect}
              />
              <div className="mt-4 flex flex-wrap items-center gap-3 text-sm text-slate-500">
                <span>No data of your own?</span>
                <DemoDataButton onDone={handleDemo} onError={(msg) => addLog(entry('ERROR', msg))} />
              </div>
            </>
          ) : (
            <div className="space-y-4">
              <div className="flex items-center gap-3 rounded-lg bg-space-800 px-4 py-3">
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm text-slate-200">{selected.name}</p>
                  <p className="text-xs text-slate-500">{formatBytes(selected.size)}</p>
                </div>
                {!uploading && (
                  <button
                    type="button"
                    onClick={() => setSelected(null)}
                    aria-label="Remove selected file"
                    className="rounded-md p-1.5 text-slate-500 hover:bg-space-700 hover:text-slate-200"
                  >
                    <X size={16} aria-hidden="true" />
                  </button>
                )}
              </div>

              {uploading ? (
                <div>
                  <div
                    className="h-2 overflow-hidden rounded-full bg-space-700"
                    role="progressbar"
                    aria-valuenow={progress}
                    aria-valuemin={0}
                    aria-valuemax={100}
                  >
                    <div
                      className="h-full bg-accent-500 transition-all"
                      style={{ width: `${progress}%` }}
                    />
                  </div>
                  <p className="mt-1 text-xs text-slate-400">
                    {progress < 100 ? `Uploading… ${progress}%` : 'Checking file…'}
                  </p>
                </div>
              ) : (
                <button
                  type="button"
                  onClick={handleUpload}
                  className="w-full rounded-lg bg-accent-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-accent-500"
                >
                  Upload
                </button>
              )}
            </div>
          )}
        </Panel>

        <div className="grid gap-6 lg:grid-cols-2">
          <Panel title="Your files">
            <FileList files={files} onDelete={handleDelete} busyId={deletingId} />
          </Panel>
          <Panel
            title="Activity"
            actions={
              log.length > 0 && (
                <button
                  type="button"
                  onClick={() => setLog([])}
                  className="text-xs text-slate-500 hover:text-slate-300"
                >
                  Clear
                </button>
              )
            }
          >
            <ActivityLog entries={log} />
          </Panel>
        </div>
      </div>
    </>
  )
}
