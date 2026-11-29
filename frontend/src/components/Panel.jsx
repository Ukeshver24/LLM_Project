// A dark card used for every section on a page (like the panels in the report).
export default function Panel({ title, actions, children, className = '' }) {
  return (
    <section className={`rounded-xl border border-space-700 bg-space-900/80 p-5 ${className}`}>
      {(title || actions) && (
        <header className="mb-4 flex items-center justify-between gap-3">
          {title && <h2 className="text-sm font-semibold text-slate-200">{title}</h2>}
          {actions}
        </header>
      )}
      {children}
    </section>
  )
}
