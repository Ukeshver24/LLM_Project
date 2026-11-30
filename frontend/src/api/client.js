// Small helpers for calling the AstroMind backend.
// All requests go to relative "/api/..." URLs; Vite forwards them to FastAPI.

const BACKEND_DOWN = 'Cannot reach the backend. Is the FastAPI server running?'

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

// Turn a FastAPI error body into one readable sentence.
function errorMessage(body, status) {
  const detail = body?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length) {
    return detail.map((d) => d?.msg ?? String(d)).join('; ')
  }
  return `Request failed (HTTP ${status})`
}

// 502/503/504 come from the Vite proxy when FastAPI is not running.
const isProxyDown = (status) => [502, 503, 504].includes(status)

export async function apiRequest(method, path, { signal, timeoutMs = 8000, body } = {}) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  signal?.addEventListener('abort', () => controller.abort())

  try {
    const init = { method, signal: controller.signal }
    if (body !== undefined) {
      init.headers = { 'Content-Type': 'application/json' }
      init.body = JSON.stringify(body)
    }
    const response = await fetch(`/api${path}`, init)
    if (!response.ok) {
      if (isProxyDown(response.status)) throw new ApiError(BACKEND_DOWN, response.status)
      const body = await response.json().catch(() => null)
      throw new ApiError(errorMessage(body, response.status), response.status)
    }
    if (response.status === 204) return null
    return await response.json()
  } catch (err) {
    if (err instanceof ApiError) throw err
    if (err.name === 'AbortError') throw new ApiError('The backend did not respond in time.', 0)
    throw new ApiError(BACKEND_DOWN, 0)
  } finally {
    clearTimeout(timer)
  }
}

export const getHealth = (options) => apiRequest('GET', '/health', options)
export const listUploads = (options) => apiRequest('GET', '/uploads', options)
export const deleteUpload = (id) => apiRequest('DELETE', `/uploads/${id}`)
export const getParsed = (id, options) =>
  apiRequest('GET', `/uploads/${id}/parsed`, { timeoutMs: 60000, ...options })
export const getCatalogue = (options) =>
  apiRequest('GET', '/catalogue', { timeoutMs: 120000, ...options })
export const loadDemoData = () => apiRequest('POST', '/demo/load', { timeoutMs: 60000 })
export const CATALOGUE_CSV_URL = '/api/catalogue.csv'

export const getPlanets = (options) =>
  apiRequest('GET', '/knowledge/planets', { timeoutMs: 120000, ...options })
export const getKnowledgeStatus =(options) => apiRequest('GET', '/knowledge/status', options)
export const buildKnowledgeIndex = () => apiRequest('POST', '/knowledge/index')
// The first search loads the embedding model, which can take a little while.
export const searchKnowledge = (query, topK = 5) =>
  apiRequest('POST', '/knowledge/search', { body: { query, top_k: topK }, timeoutMs: 120000 })

export const getVisualizeTargets = (options) =>
  apiRequest('GET', '/visualize/targets', { timeoutMs: 60000, ...options })
export const getLightCurve = (target, planet, binMinutes, options) => {
  const q = new URLSearchParams({ target, bin_minutes: String(binMinutes) })
  if (planet) q.set('planet', planet)
  return apiRequest('GET', `/visualize/lightcurve?${q}`, { timeoutMs: 120000, ...options })
}
export const getSpectrum = (ref, smooth, options) =>
  apiRequest('GET', `/visualize/spectrum?${new URLSearchParams({ ref, smooth: String(smooth) })}`, {
    timeoutMs: 60000,
    ...options,
  })

export const listReports = (options) => apiRequest('GET', '/reports', options)
export const getReport = (id, options) => apiRequest('GET', `/reports/${id}`, options)
export const deleteReport = (id) => apiRequest('DELETE', `/reports/${id}`)
// Generating runs the light-curve analysis and the AI summary, so allow time.
export const createReport = (target, planet, includeAi) =>
  apiRequest('POST', '/reports', { body: { target, planet: planet || null, include_ai: includeAi }, timeoutMs: 180000 })
export const reportFileUrl = (id, name) => `/api/reports/${id}/files/${name}`

export const getAssistantStatus = (options) => apiRequest('GET', '/assistant/status', options)
export const askAssistant = (question, history) =>
  apiRequest('POST', '/assistant/ask', { body: { question, history }, timeoutMs: 120000 })

// Upload one file. Uses XMLHttpRequest because fetch() cannot report upload progress.
export function uploadFile(file, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', '/api/uploads')
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) onProgress?.(Math.round((e.loaded / e.total) * 100))
    }
    xhr.onload = () => {
      let body = null
      try {
        body = JSON.parse(xhr.responseText)
      } catch {
        // not JSON
      }
      if (xhr.status >= 200 && xhr.status < 300) resolve(body)
      else if (isProxyDown(xhr.status)) reject(new ApiError(BACKEND_DOWN, xhr.status))
      else reject(new ApiError(errorMessage(body, xhr.status), xhr.status))
    }
    xhr.onerror = () => reject(new ApiError(BACKEND_DOWN, 0))

    const form = new FormData()
    form.append('file', file)
    xhr.send(form)
  })
}
