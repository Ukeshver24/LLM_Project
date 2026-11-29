import { lazy, Suspense } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router'

import Layout from './components/Layout'
import { STEPS } from './config/steps'
import AssistantPage from './pages/AssistantPage'
import CataloguePage from './pages/CataloguePage'
import HomePage from './pages/HomePage'
import IngestionPage from './pages/IngestionPage'
import KnowledgePage from './pages/KnowledgePage'
import NotFoundPage from './pages/NotFoundPage'
import ParsingPage from './pages/ParsingPage'
import ReportPage from './pages/ReportPage'
import StepPlaceholderPage from './pages/StepPlaceholderPage'

// The chart library is large, so the visualization page is loaded only when opened.
const VisualizePage = lazy(() => import('./pages/VisualizePage'))

// Steps that already have a real page. All others show a placeholder.
const STEP_PAGES = {
  '/ingestion': IngestionPage,
  '/parsing': ParsingPage,
  '/parameters': CataloguePage,
  '/knowledge': KnowledgePage,
  '/reasoning': AssistantPage,
  '/visualize': VisualizePage,
  '/report': ReportPage,
}

export default function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={<p className="p-8 text-sm text-slate-400">Loading…</p>}>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<HomePage />} />
            {/* Each step gets its real page in its own phase; placeholders until then. */}
            {STEPS.map((step) => {
              const Page = STEP_PAGES[step.path] ?? StepPlaceholderPage
              return <Route key={step.path} path={step.path} element={<Page step={step} />} />
            })}
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </Suspense>
    </BrowserRouter>
  )
}
