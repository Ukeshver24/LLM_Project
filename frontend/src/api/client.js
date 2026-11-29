// Small helper for calling the AstroMind backend.
// All requests go to relative "/api/..." URLs; Vite forwards them to FastAPI.

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export async function apiGet(path, { signal, timeoutMs = 8000 } = {}) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  signal?.addEventListener('abort', () => controller.abort())

  try {
    const response = await fetch(`/api${path}`, { signal: controller.signal })
    if (!response.ok) {
      // 502/503/504 come from the Vite proxy when FastAPI is not running.
      if ([502, 503, 504].includes(response.status)) {
        throw new ApiError('Cannot reach the backend. Is the FastAPI server running?', response.status)
      }
      let detail = `Request failed (HTTP ${response.status})`
      try {
        const body = await response.json()
        if (body?.detail) detail = String(body.detail)
      } catch {
        // response was not JSON; keep the generic message
      }
      throw new ApiError(detail, response.status)
    }
    return await response.json()
  } catch (err) {
    if (err instanceof ApiError) throw err
    if (err.name === 'AbortError') throw new ApiError('The backend did not respond in time.', 0)
    throw new ApiError('Cannot reach the backend. Is the FastAPI server running?', 0)
  } finally {
    clearTimeout(timer)
  }
}

export const getHealth = (options) => apiGet('/health', options)
