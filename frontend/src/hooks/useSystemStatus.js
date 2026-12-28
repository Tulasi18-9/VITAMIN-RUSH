import { useCallback, useEffect, useState } from 'react'
import { getReadiness } from '../services/health'

export default function useSystemStatus() {
  const [attempt, setAttempt] = useState(0)
  const [state, setState] = useState({ phase: 'loading', data: null, error: null })

  useEffect(() => {
    const controller = new AbortController()
    getReadiness(controller.signal)
      .then((data) => setState({ phase: data.status === 'ready' ? 'ready' : 'degraded', data, error: null }))
      .catch((error) => {
        if (error.name !== 'AbortError') setState({ phase: 'offline', data: null, error: error.message })
      })
    return () => controller.abort()
  }, [attempt])

  const retry = useCallback(() => {
    setState({ phase: 'loading', data: null, error: null })
    setAttempt((n) => n + 1)
  }, [])
  return { ...state, retry }
}
