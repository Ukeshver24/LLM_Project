import { useCallback, useEffect, useState } from 'react'

import { listUploads } from '../api/client'

// Loads the list of uploaded files once (and on refresh()).
export function useUploads() {
  const [state, setState] = useState({ files: [], loading: true, error: null })

  const refresh = useCallback(async () => {
    try {
      const data = await listUploads()
      setState({ files: data.files, loading: false, error: null })
    } catch (err) {
      setState((s) => ({ ...s, loading: false, error: err.message }))
    }
  }, [])

  useEffect(() => {
    const t = setTimeout(refresh, 0)
    return () => clearTimeout(t)
  }, [refresh])

  return { ...state, refresh }
}
