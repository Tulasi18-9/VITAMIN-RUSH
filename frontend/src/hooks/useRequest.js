import { useCallback, useEffect, useState } from 'react'

/** Runs load(signal) whenever `key` changes. Old data stays visible while new data loads. A null key waits. */
export default function useRequest(key, load) {
  const [state, setState] = useState({ key: null, data: null, error: null })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (key === null) return undefined
    const controller = new AbortController()
    load(controller.signal)
      .then((data) => !controller.signal.aborted && setState({ key, data, error: null }))
      .catch((error) => !controller.signal.aborted && setState({ key, data: null, error }))
    return () => controller.abort()
    // `key` describes everything load depends on.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, attempt])

  const retry = useCallback(() => { setState({ key: null, data: null, error: null }); setAttempt((n) => n + 1) }, [])
  return { data: state.data, error: state.key === key ? state.error : null, loading: key !== null && state.key !== key, retry }
}
