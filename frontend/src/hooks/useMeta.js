import { useEffect, useState } from 'react'
import api from '../services/api'

// Form options (categories, conditions, urgencies, cities) from GET /api/meta.
// Fetched once per page load and shared by every component.
let cached = null
let inflight = null

function loadMeta() {
  inflight ??= api
    .get('/meta')
    .then((response) => {
      cached = response.data
      return cached
    })
    .catch((error) => {
      inflight = null // allow a retry on the next mount
      throw error
    })
  return inflight
}

function toLookup(options = []) {
  return Object.fromEntries(options.map((option) => [option.value, option.label]))
}

export function useMeta() {
  const [meta, setMeta] = useState(cached)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (cached) return undefined
    let active = true
    loadMeta()
      .then((data) => active && setMeta(data))
      .catch((err) => active && setError(err))
    return () => {
      active = false
    }
  }, [])

  return {
    meta,
    error,
    labels: {
      category: toLookup(meta?.categories),
      condition: toLookup(meta?.conditions),
      urgency: toLookup(meta?.urgencies),
    },
  }
}
