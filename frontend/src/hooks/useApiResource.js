import { useCallback, useEffect, useRef, useState } from 'react'

/**
 * Load data from the API and keep it in state.
 *   const { data, error, loading, reload } = useApiResource(() => listDonations(), 'donations')
 * Changing `key` (or calling reload) re-fetches. Previous data stays visible while
 * reloading, so lists do not flicker.
 */
export function useApiResource(fetcher, key = '') {
  const fetcherRef = useRef(fetcher)
  const [version, setVersion] = useState(0)
  const requestKey = `${key}#${version}`
  // `settledKey` records which request the current data/error belong to;
  // loading is derived from it instead of being set at the start of each fetch.
  const [state, setState] = useState({ data: null, error: null, settledKey: null })

  useEffect(() => {
    fetcherRef.current = fetcher
  })

  useEffect(() => {
    let active = true
    fetcherRef
      .current()
      .then((data) => active && setState({ data, error: null, settledKey: requestKey }))
      .catch((error) => active && setState((current) => ({ ...current, error, settledKey: requestKey })))
    return () => {
      active = false
    }
  }, [requestKey])

  const reload = useCallback(() => setVersion((v) => v + 1), [])
  return { data: state.data, error: state.error, loading: state.settledKey !== requestKey, reload }
}
