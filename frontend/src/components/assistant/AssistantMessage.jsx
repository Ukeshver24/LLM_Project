import AnswerText from './AnswerText'

// Remove citation markers like [1], [Data], [General] so only the plain answer is shown.
function stripCitations(text) {
  return text
    .replace(/\s*\[(?:\d+|Data|General)\]/gi, '')
    .replace(/[ \t]+([.,;:!?])/g, '$1')
    .trim()
}

// One assistant answer: just the answer text (user preference: no sources, chips or trace).
export default function AssistantMessage({ result }) {
  return (
    <div className="rounded-xl border border-space-700 bg-space-900/80 p-4">
      <AnswerText text={stripCitations(result.answer)} />
    </div>
  )
}
