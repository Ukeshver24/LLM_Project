import { BrowserRouter, Route, Routes } from 'react-router'

import Layout from './components/Layout'
import { STEPS } from './config/steps'
import HomePage from './pages/HomePage'
import NotFoundPage from './pages/NotFoundPage'
import StepPlaceholderPage from './pages/StepPlaceholderPage'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<HomePage />} />
          {/* Each step gets its real page in its own phase; placeholders until then. */}
          {STEPS.map((step) => (
            <Route key={step.path} path={step.path} element={<StepPlaceholderPage step={step} />} />
          ))}
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
