import { Fragment } from 'react'

// Renders the assistant's plain-text answer: paragraphs, "- " bullets, **bold**,
// and citation markers [1] / [Data] as small chips. No HTML from the model is used.
export default function AnswerText({ text, onCite }) {
  const blocks = text.split(/\n\s*\n/)
  return (
    <div className="space-y-2 text-sm leading-relaxed text-slate-200">
      {blocks.map((block, b) => {
        const lines = block.split('\n').filter((l) => l.trim())
        if (lines.length && lines.every((l) => /^\s*[-*•]\s+/.test(l))) {
          return (
            <ul key={b} className="list-disc space-y-1 pl-5">
              {lines.map((l, i) => (
                <li key={i}>
                  <Inline text={l.replace(/^\s*[-*•]\s+/, '')} onCite={onCite} />
                </li>
              ))}
            </ul>
          )
        }
        return (
          <p key={b}>
            {lines.map((l, i) => (
              <Fragment key={i}>
                {i > 0 && <br />}
                <Inline text={l} onCite={onCite} />
              </Fragment>
            ))}
          </p>
        )
      })}
    </div>
  )
}

function Inline({ text, onCite }) {
  // split into **bold**, [n]/[Data] citations and normal text
  const parts = text.split(/(\*\*[^*]+\*\*|\[(?:\d+|Data|General)\])/g).filter(Boolean)
  return parts.map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={i} className="font-semibold text-white">{part.slice(2, -2)}</strong>
    }
    if (part === '[General]') {
      return (
        <span
          key={i}
          title="From the AI's general knowledge, not from your data or the papers"
          className="mx-0.5 rounded bg-amber-500/15 px-1 align-baseline text-[11px] font-semibold text-amber-300"
        >
          General
        </span>
      )
    }
    const cite = part.match(/^\[(\d+|Data)\]$/)
    if (cite) {
      const isData = cite[1] === 'Data'
      return (
        <button
          key={i}
          type="button"
          onClick={() => onCite?.(cite[1])}
          title={isData ? 'From your uploaded catalogue data' : `Source ${cite[1]}`}
          className={`mx-0.5 rounded px-1 align-baseline text-[11px] font-semibold ${
            isData ? 'bg-emerald-500/15 text-emerald-300' : 'bg-accent-500/20 text-accent-400 hover:bg-accent-500/30'
          }`}
        >
          {cite[1]}
        </button>
      )
    }
    return <Fragment key={i}>{part}</Fragment>
  })
}
