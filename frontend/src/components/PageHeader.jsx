export default function PageHeader({ step, title, description }) {
  return (
    <header className="mb-8">
      <h1 className="text-2xl font-semibold text-white">
        {step != null && <span className="text-accent-400">Step {step}: </span>}
        {title}
      </h1>
      {description && <p className="mt-2 text-sm text-slate-400">{description}</p>}
    </header>
  )
}
