import { Loader, RotateCcw, Send } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'

import { askAssistant, getAssistantStatus, getKnowledgeStatus, listUploads } from '../api/client'
import AssistantMessage from '../components/assistant/AssistantMessage'
import PageHeader from '../components/PageHeader'
import Panel from '../components/Panel'

const EXAMPLES = [
  'Is Kepler-186f in the habitable zone?',
  'Compare the host stars of Kepler-186 and Kepler-452.',
  'What does the PDCSAP_FLUX column in a Kepler light curve contain?',
  'What is a black hole?',
]
const STORAGE_KEY = 'astromind-chat'

function loadChat() {
  try {
    return JSON.parse(sessionStorage.getItem(STORAGE_KEY)) ?? []
  } catch {
    return []
  }
}

export default function AssistantPage({ step }) {
  const [messages, setMessages] = useState(loadChat) // {question, result?, error?}
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [checks, setChecks] = useState(null)
  const endRef = useRef(null)

  // Keep the conversation while moving between pages (cleared when the tab closes).
  useEffect(() => {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(messages))
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages])

  useEffect(() => {
    const controller = new AbortController()
    Promise.allSettled([
      getAssistantStatus({ signal: controller.signal }),
      getKnowledgeStatus({ signal: controller.signal }),
      listUploads({ signal: controller.signal }),
    ]).then(([ai, kb, up]) => {
      if (controller.signal.aborted) return
      setChecks({
        ai: ai.status === 'fulfilled' ? ai.value : null,
        kbReady: kb.status === 'fulfilled' && Boolean(kb.value.index),
        hasData: up.status === 'fulfilled' && up.value.files.length > 0,
        offline: ai.status === 'rejected' ? ai.reason.message : null,
      })
    })
    return () => controller.abort()
  }, [])

  const ask = async (text) => {
    const question = (text ?? input).trim()
    if (!question || busy) return
    setInput('')
    setBusy(true)
    const history = messages
      .filter((m) => m.result)
      .slice(-3)
      .map((m) => ({ question: m.question, answer: m.result.answer }))
    setMessages((prev) => [...prev, { question }])
    try {
      const result = await askAssistant(question, history)
      setMessages((prev) => prev.map((m, i) => (i === prev.length - 1 ? { question, result } : m)))
    } catch (err) {
      setMessages((prev) => prev.map((m, i) => (i === prev.length - 1 ? { question, error: err.message } : m)))
    } finally {
      setBusy(false)
    }
  }

  const ready = checks?.ai?.configured && !checks?.offline

  return (
    <>
      <PageHeader step={step.number} title="Ask AstroMind" description={step.description} />

      <div className="space-y-4">
        {checks && <Readiness checks={checks} />}

        {messages.length === 0 && (
          <Panel>
            <p className="mb-3 text-sm text-slate-400">
              Ask anything about astronomy: your uploaded stars, the research papers, or general topics like
              black holes and the Sun. Answers cite their sources.
            </p>
            <div className="flex flex-wrap gap-2">
              {EXAMPLES.map((ex) => (
                <button
                  key={ex}
                  type="button"
                  disabled={!ready || busy}
                  onClick={() => ask(ex)}
                  className="rounded-full border border-space-600 px-3 py-1 text-xs text-slate-400 hover:border-accent-500 hover:text-slate-200 disabled:opacity-40"
                >
                  {ex}
                </button>
              ))}
            </div>
          </Panel>
        )}

        <div className="space-y-4">
          {messages.map((m, i) => (
            <div key={i} className="space-y-2">
              <div className="ml-auto w-fit max-w-[85%] rounded-xl bg-accent-600/25 px-4 py-2 text-sm text-slate-100">
                {m.question}
              </div>
              {m.result && <AssistantMessage result={m.result} />}
              {m.error && (
                <div className="flex items-center gap-3 rounded-xl border border-rose-500/30 bg-rose-500/5 px-4 py-3 text-sm text-rose-300">
                  <span className="flex-1">{m.error}</span>
                  <button type="button" onClick={() => ask(m.question)} disabled={busy} className="text-xs underline">
                    Try again
                  </button>
                </div>
              )}
              {!m.result && !m.error && (
                <p className="flex items-center gap-2 text-sm text-slate-400">
                  <Loader size={15} className="animate-spin" aria-hidden="true" /> Searching sources and writing an answer…
                </p>
              )}
            </div>
          ))}
          <div ref={endRef} />
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault()
            ask()
          }}
          className="sticky bottom-0 space-y-2 bg-gradient-to-t from-space-950 via-space-950 to-transparent pt-4"
        >
          <div className="flex gap-2">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  ask()
                }
              }}
              rows={2}
              maxLength={1000}
              placeholder="Ask AstroMind about your data or a celestial object…"
              aria-label="Your question"
              disabled={!ready}
              className="flex-1 resize-none rounded-xl border border-space-600 bg-space-800 px-4 py-3 text-sm text-slate-200 placeholder:text-slate-500 focus:border-accent-500 focus:outline-none disabled:opacity-50"
            />
            <div className="flex flex-col gap-2">
              <button
                type="submit"
                disabled={!ready || busy || !input.trim()}
                aria-label="Send"
                className="flex-1 rounded-xl bg-accent-600 px-4 text-white hover:bg-accent-500 disabled:opacity-40"
              >
                <Send size={16} aria-hidden="true" />
              </button>
              {messages.length > 0 && (
                <button
                  type="button"
                  onClick={() => setMessages([])}
                  disabled={busy}
                  title="New conversation"
                  aria-label="New conversation"
                  className="rounded-xl border border-space-600 px-4 py-1.5 text-slate-400 hover:bg-space-800"
                >
                  <RotateCcw size={14} aria-hidden="true" />
                </button>
              )}
            </div>
          </div>
          <p className="text-xs text-slate-500">
            [1] = research paper · Data = your uploaded data · General = the AI's general knowledge.
            Statements about habitability are preliminary; check important facts in the sources.
          </p>
        </form>
      </div>
    </>
  )
}

function Readiness({ checks }) {
  const items = []
  if (checks.offline) items.push(<span key="off" className="text-rose-300">{checks.offline}</span>)
  else if (!checks.ai?.configured)
    items.push(<span key="ai" className="text-rose-300">The AI service is not configured (set LLM_MODEL and LLM_API_KEY in .env).</span>)
  if (!checks.kbReady)
    items.push(
      <span key="kb">
        The literature index is not built: <Link to="/knowledge" className="text-accent-400 underline">build it on Step 4</Link>.
      </span>,
    )
  if (!checks.hasData)
    items.push(
      <span key="data">
        No data uploaded: <Link to="/ingestion" className="text-accent-400 underline">load the demo data</Link> to ask about specific stars.
      </span>,
    )
  if (!items.length) {
    return (
      <p className="text-xs text-slate-500">
        Using {checks.ai.model} · your uploaded data · indexed literature
      </p>
    )
  }
  return (
    <div className="space-y-1 rounded-xl border border-amber-500/30 bg-amber-500/5 px-4 py-3 text-sm text-amber-200">
      {items.map((item, i) => (
        <p key={i}>{item}</p>
      ))}
    </div>
  )
}
