import { useCallback, useEffect, useState } from 'react'

import { getHealth } from '../api/client'

// Checks the backend's /api/health endpoint and re-checks every 15 seconds.
export function useBackendHealth(intervalMs = 15000) {
  const [state, setState] = useState({ status: 'loading', data: null, error: null })

  const check = useCallback(async (signal) => {
    try {
      const data = await getHealth({ signal })
      setState({ status: 'online', data, error: null })
    } catch (err) {
      if (signal?.aborted) return
      setState({ status: 'offline', data: null, error: err.message })
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    // Schedule the first check (instead of calling it directly inside the effect),
    // then repeat on an interval.
    const first = setTimeout(() => check(controller.signal), 0)
    const timer = setInterval(() => check(controller.signal), intervalMs)
    return () => {
      controller.abort()
      clearTimeout(first)
      clearInterval(timer)
    }
  }, [check, intervalMs])

  return { ...state, refresh: () => check() }
}
