import { ExternalLink } from 'lucide-react'
import { useState } from 'react'

// One retrieved passage with its citation and match score.
export default function SourceCard({ hit, index }) {
  const [expanded, setExpanded] = useState(false)
  const long = hit.text.length > 420
  const text = expanded || !long ? hit.text : `${hit.text.slice(0, 420)}…`

  return (
    <li className="rounded-xl border border-space-700 bg-space-900/80 p-4">
      <div className="mb-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
        <span className="text-xs text-slate-500">[{index}]</span>
        <span className="font-medium text-slate-100">{hit.citation}</span>
        <span className="text-xs text-slate-500">page {hit.page}</span>
        {hit.mentions?.length > 0 && (
          <span className="rounded-full bg-emerald-500/10 px-2 py-0.5 text-xs text-emerald-300">
            mentions {hit.mentions.join(', ')}
          </span>
        )}
        <span
          className="ml-auto rounded-full bg-accent-500/15 px-2 py-0.5 text-xs font-medium text-accent-400"
          title="How close this passage is in meaning to your question (cosine similarity)"
        >
          {hit.match_percent}% match
        </span>
      </div>
      <p className="text-sm leading-relaxed text-slate-300">{text}</p>
      <div className="mt-2 flex flex-wrap items-center gap-4 text-xs">
        {long && (
          <button type="button" onClick={() => setExpanded(!expanded)} className="text-slate-400 hover:text-slate-200">
            {expanded ? 'Show less' : 'Show more'}
          </button>
        )}
        <span className="truncate text-slate-500" title={hit.title}>{hit.title}</span>
        <a href={hit.url} target="_blank" rel="noreferrer" className="flex items-center gap-1 text-accent-400 hover:underline">
          Source <ExternalLink size={11} aria-hidden="true" />
        </a>
        {hit.doi && (
          <a href={`https://doi.org/${hit.doi}`} target="_blank" rel="noreferrer" className="text-accent-400 hover:underline">
            DOI
          </a>
        )}
      </div>
    </li>
  )
}
